/* SPDX-License-Identifier: GPL-2.0-or-later */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <linux/udmabuf.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#include <wayland-client.h>
#include <libdrm/drm_fourcc.h>
#include "linux-dmabuf-client.h"

#define WIDTH 64
#define HEIGHT 64
#define STRIDE (WIDTH*4)
#define SIZE (STRIDE*HEIGHT)
#define MAX_TABLE (1024u*1024u)

struct fmt_entry {uint32_t format,pad; uint64_t modifier;};
_Static_assert(sizeof(struct fmt_entry)==16,"dmabuf table ABI");

struct probe {
    struct wl_display *display;
    struct zwp_linux_dmabuf_v1 *dmabuf;
    struct zwp_linux_dmabuf_feedback_v1 *feedback;
    const struct fmt_entry *table;
    size_t table_size;
    dev_t main_dev, tranche_dev;
    unsigned flags;
    bool done, invalid, ar, xr, tr_ar, tr_xr;
};
static void reg_global(void *data, struct wl_registry *r, uint32_t name, const char *iface, uint32_t version) {
    struct probe *p=data;
    if (!strcmp(iface,zwp_linux_dmabuf_v1_interface.name) && version>=4 && !p->dmabuf)
        p->dmabuf=wl_registry_bind(r,name,&zwp_linux_dmabuf_v1_interface,4);
}
static void reg_remove(void *d,struct wl_registry *r,uint32_t n){(void)d;(void)r;(void)n;}
static const struct wl_registry_listener reg_listener={reg_global,reg_remove};
static void dmabuf_format(void *d,struct zwp_linux_dmabuf_v1 *m,uint32_t f){(void)d;(void)m;(void)f;}
static void dmabuf_modifier(void *d,struct zwp_linux_dmabuf_v1*m,uint32_t f,uint32_t hi,uint32_t lo){(void)d;(void)m;(void)f;(void)hi;(void)lo;}
static const struct zwp_linux_dmabuf_v1_listener dmabuf_listener={dmabuf_format,dmabuf_modifier};

static void fb_done(void *data,struct zwp_linux_dmabuf_feedback_v1 *f){(void)f;((struct probe*)data)->done=true;}
static void fb_table(void *data,struct zwp_linux_dmabuf_feedback_v1 *f,int32_t fd,uint32_t size){
    (void)f;struct probe*p=data;
    if(p->table || !size || size>MAX_TABLE || size%sizeof(struct fmt_entry)){p->invalid=true;close(fd);return;}
    void *m=mmap(NULL,size,PROT_READ,MAP_PRIVATE,fd,0);
    close(fd);
    if(m==MAP_FAILED){p->invalid=true;return;}
    p->table=m;p->table_size=size;
}
static bool deserialize(dev_t *dst, const struct wl_array*a){
    if(a->size!=sizeof(*dst))return false;
    memcpy(dst,a->data,sizeof(*dst));return true;
}
static void fb_main(void*data,struct zwp_linux_dmabuf_feedback_v1*f,struct wl_array*a){(void)f;struct probe*p=data;if(!deserialize(&p->main_dev,a))p->invalid=true;}
static void fb_tranche_done(void*data,struct zwp_linux_dmabuf_feedback_v1*f){
    (void)f;struct probe*p=data;
    if(p->main_dev && p->tranche_dev==p->main_dev && p->flags==0){p->ar|=p->tr_ar;p->xr|=p->tr_xr;}
    p->tranche_dev=0;p->flags=0;p->tr_ar=false;p->tr_xr=false;
}
static void fb_target(void*data,struct zwp_linux_dmabuf_feedback_v1*f,struct wl_array*a){(void)f;struct probe*p=data;if(!deserialize(&p->tranche_dev,a))p->invalid=true;}
static void fb_formats(void*data,struct zwp_linux_dmabuf_feedback_v1*f,struct wl_array*a){
    (void)f;struct probe*p=data;
    if(!p->table||a->size%sizeof(uint16_t)){p->invalid=true;return;}
    uint16_t *idx;wl_array_for_each(idx,a){
        if(*idx>=p->table_size/sizeof(*p->table)){p->invalid=true;return;}
        const struct fmt_entry*e=&p->table[*idx];
        if(e->modifier==DRM_FORMAT_MOD_LINEAR){p->tr_ar|=e->format==DRM_FORMAT_ARGB8888;p->tr_xr|=e->format==DRM_FORMAT_XRGB8888;}
    }
}
static void fb_flags(void*data,struct zwp_linux_dmabuf_feedback_v1*f,uint32_t flags){(void)f;((struct probe*)data)->flags=flags;}
static const struct zwp_linux_dmabuf_feedback_v1_listener fb_listener={fb_done,fb_table,fb_main,fb_tranche_done,fb_target,fb_formats,fb_flags};

struct ack { bool done, ok; struct wl_buffer *buffer; };
static void params_created(void*data,struct zwp_linux_buffer_params_v1*p,struct wl_buffer*b){(void)p;struct ack*a=data;a->done=true;a->ok=b!=NULL;a->buffer=b;}
static void params_failed(void*data,struct zwp_linux_buffer_params_v1*p){(void)p;((struct ack*)data)->done=true;}
static const struct zwp_linux_buffer_params_v1_listener params_listener={params_created,params_failed};

static int canary(struct probe*p,int udmabuf_fd,uint32_t fmt,const char*label){
    int mem=memfd_create("rodin-parent-import-canary",MFD_CLOEXEC|MFD_ALLOW_SEALING);
    if(mem<0){perror("memfd_create");return 1;}
    if(ftruncate(mem,SIZE)<0 || fcntl(mem,F_ADD_SEALS,F_SEAL_SHRINK|F_SEAL_SEAL)<0){perror("memfd setup");close(mem);return 1;}
    struct udmabuf_create req={.memfd=(uint32_t)mem,.flags=UDMABUF_FLAGS_CLOEXEC,.offset=0,.size=SIZE};
    int dmabuf=ioctl(udmabuf_fd,UDMABUF_CREATE,&req);
    close(mem);
    if(dmabuf<0){perror("UDMABUF_CREATE");return 1;}
    struct zwp_linux_buffer_params_v1*params=zwp_linux_dmabuf_v1_create_params(p->dmabuf);
    if(!params){close(dmabuf);return 1;}
    struct ack ack={0};
    zwp_linux_buffer_params_v1_add_listener(params,&params_listener,&ack);
    zwp_linux_buffer_params_v1_add(params,dmabuf,0,0,STRIDE,0,0);
    close(dmabuf);
    // ASYNCHRONOUS create/created/failed only; no wl_surface or attach.
    zwp_linux_buffer_params_v1_create(params,WIDTH,HEIGHT,fmt,0);
    for(int i=0;i<3&&!ack.done;i++){
        if(wl_display_roundtrip(p->display)<0)break;
    }
    printf("%s 64x64 stride=%d modifier=LINEAR async=%s\n",label,STRIDE,ack.done?(ack.ok?"CREATED":"FAILED"):"NO_ACK");
    if(ack.buffer)wl_buffer_destroy(ack.buffer);
    zwp_linux_buffer_params_v1_destroy(params);
    if(wl_display_roundtrip(p->display)<0){fprintf(stderr,"parent protocol error=%d\n",wl_display_get_error(p->display));return 1;}
    return ack.done&&ack.ok?0:1;
}
int main(int argc,char**argv){
    const bool check=argc==2&&!strcmp(argv[1],"--check-only");
    if(argc>2||(argc==2&&!check))return 2;
    struct probe p={0};int rc=1,ud=-1;
    p.display=wl_display_connect(NULL);
    if(!p.display){perror("wl_display_connect");return 1;}
    struct wl_registry*r=wl_display_get_registry(p.display);
    wl_registry_add_listener(r,&reg_listener,&p);
    if(wl_display_roundtrip(p.display)<0||!p.dmabuf){fprintf(stderr,"no linux-dmabuf v4\n");goto out;}
    zwp_linux_dmabuf_v1_add_listener(p.dmabuf,&dmabuf_listener,&p);
    p.feedback=zwp_linux_dmabuf_v1_get_default_feedback(p.dmabuf);
    zwp_linux_dmabuf_feedback_v1_add_listener(p.feedback,&fb_listener,&p);
    for(int i=0;i<3&&!p.done;i++)if(wl_display_roundtrip(p.display)<0)goto out;
    printf("parent main device=0x%" PRIxMAX " non-scanout AR24_LINEAR=%d XR24_LINEAR=%d feedback_complete=%d\n",(uintmax_t)p.main_dev,p.ar,p.xr,p.done&&!p.invalid);
    if(!p.done||p.invalid||p.main_dev!=0xe200||!p.ar||!p.xr){fprintf(stderr,"strict feedback gate rejected\n");goto out;}
    if(check){rc=0;goto out;}
    ud=open("/dev/udmabuf",O_RDWR|O_CLOEXEC);
    if(ud<0){perror("open /dev/udmabuf");goto out;}
    struct stat st;
    if(fstat(ud,&st)<0 || !S_ISCHR(st.st_mode) || major(st.st_rdev)!=10 || minor(st.st_rdev)!=258){fprintf(stderr,"unexpected udmabuf identity\n");goto out;}
    // Stop after first failure, no retry or format substitution.
    if(canary(&p,ud,DRM_FORMAT_ARGB8888,"AR24")||canary(&p,ud,DRM_FORMAT_XRGB8888,"XR24"))goto out;
    rc=0;
out:
    if(ud>=0)close(ud);
    if(p.feedback)zwp_linux_dmabuf_feedback_v1_destroy(p.feedback);
    if(p.dmabuf)zwp_linux_dmabuf_v1_destroy(p.dmabuf);
    if(r)wl_registry_destroy(r);
    if(p.table)munmap((void*)p.table,p.table_size);
    wl_display_disconnect(p.display);
    return rc;
}
