// SPDX-License-Identifier: MIT
// A short xdg-shell / wl_shm test independent of Qt, codecs and DMA-BUF.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include "xdg-shell-client.h"

enum { NBUF=2, NOUTPUT=16, PHASES=5 };
struct output { uint32_t id; struct wl_output *p; char name[64]; int w,h; };
struct buf { struct wl_buffer *p; uint32_t *pixels; size_t len; bool busy; };
static struct output outs[NOUTPUT], *want;
static struct buf bufs[NBUF];
static struct wl_display *d;
static struct wl_compositor *comp;
static struct wl_shm *shm;
static struct wl_surface *s;
static struct xdg_wm_base *shell;
static struct xdg_surface *xs;
static const char *expect;
static int w,h,pending_w,pending_h,commits,callbacks,entered,xrgb;
static bool configured,waiting,wrong,closed,removed,pending_full,fullscreen;
static int64_t last;
static int64_t ms(void) {
    struct timespec t; if (clock_gettime(CLOCK_MONOTONIC,&t)<0) return -1;
    return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;
}
static bool valid_size(int W,int H) { return W>0 && H>0 && W<=2712 && H<=2712 && (int64_t)W*H<=1220*2712; }
// Explicit non-blue four-corner fiducials plus an amber/green block at five positions.
// Pure integer math is shared by the live XRGB buffer and offline PPM regression.
static uint32_t pixel(int x,int y,int W,int H,int p) {
    int xx=x*1000/W,yy=y*1000/H;
    if (yy<125 && xx<170) return 0xf2e9dc;
    if (yy<125 && xx>=830) return 0xe35a76;
    if (yy>=875 && xx<170) return 0x69d4a0;
    if (yy>=875 && xx>=830) return 0xf0ab40;
    if(yy>=410 && yy<590 && xx>=60+175*p && xx<235+175*p) return p%2 ? 0x44ed99 : 0xffc24a;
    if(yy>=692 && yy<706 && xx>=60 && xx<235+175*p) return 0xa89ac6;
    return ((yy/80)%2)?0x242039:0x221c32;
}
static int num(const char *s,int max) {
    char *end;errno=0;long v=strtol(s,&end,10);
    return s!=end && !*end && !errno && v>=0 && v<=max ? (int)v : -1;
}
static int ppm(int W,int H,int p) {
    if (!valid_size(W,H) || p<0 || p>=PHASES) return 2;
    printf("P6\n%d %d\n255\n",W,H);
    for(int y=0;y<H;y++) for(int x=0;x<W;x++){uint32_t c=pixel(x,y,W,H,p); putchar(c>>16);putchar((c>>8)&255);putchar(c&255);}
    return ferror(stdout)?1:0;
}
static void geom(void *a,struct wl_output *o,int32_t x,int32_t y,int32_t pw,int32_t ph,int32_t sp,const char *make,const char *model,int32_t tr){}
static void mode(void *a,struct wl_output *o,uint32_t flags,int32_t W,int32_t H,int32_t hz){
    if(flags&WL_OUTPUT_MODE_CURRENT){struct output *out=a;out->w=W;out->h=H;}
}
static void odone(void *a,struct wl_output *o){}
static void scale(void *a,struct wl_output *o,int32_t k){}
static void oname(void *a,struct wl_output *o,const char *n){struct output *out=a;snprintf(out->name,sizeof out->name,"%s",n);}
static void desc(void *a,struct wl_output *o,const char *s){}
static const struct wl_output_listener ol={.geometry=geom,.mode=mode,.done=odone,.scale=scale,.name=oname,.description=desc};
static void format(void *a,struct wl_shm *obj,uint32_t f){if(f==WL_SHM_FORMAT_XRGB8888)xrgb=1;}
static const struct wl_shm_listener sl={.format=format};
static void ping(void *a,struct xdg_wm_base *b,uint32_t token){xdg_wm_base_pong(b,token);}
static const struct xdg_wm_base_listener bl={.ping=ping};
static void global(void *a,struct wl_registry *r,uint32_t id,const char *i,uint32_t v){
    if(!strcmp(i,"wl_compositor")&&!comp) comp=wl_registry_bind(r,id,&wl_compositor_interface,1);
    else if(!strcmp(i,"wl_shm")&&!shm){shm=wl_registry_bind(r,id,&wl_shm_interface,1);wl_shm_add_listener(shm,&sl,NULL);}
    else if(!strcmp(i,"xdg_wm_base")&&!shell){shell=wl_registry_bind(r,id,&xdg_wm_base_interface,1);xdg_wm_base_add_listener(shell,&bl,NULL);}
    else if(!strcmp(i,"wl_output")&&v>=4){
        for(int j=0;j<NOUTPUT;j++) if(!outs[j].p){outs[j].id=id;outs[j].p=wl_registry_bind(r,id,&wl_output_interface,4);wl_output_add_listener(outs[j].p,&ol,&outs[j]);return;}
        wrong=true; // never silently drop the evidence of an extra advertised output
    }
}
static void gone(void *a,struct wl_registry *r,uint32_t id){for(int j=0;j<NOUTPUT;j++)if(outs[j].id==id&&outs[j].p){if(want==&outs[j])removed=true;wl_output_release(outs[j].p);memset(&outs[j],0,sizeof outs[j]);}}
static const struct wl_registry_listener rl={.global=global,.global_remove=gone};
static void enter(void *a,struct wl_surface *su,struct wl_output *o){if(want&&o==want->p)entered=1;else wrong=true;}
static void leave(void *a,struct wl_surface *su,struct wl_output *o){if(want&&o==want->p)entered=0;}
static const struct wl_surface_listener surfl={.enter=enter,.leave=leave};
static void ready(void *a,struct xdg_surface *surf,uint32_t token){
    xdg_surface_ack_configure(surf,token);
    int W=pending_w ? pending_w : 407, H=pending_h ? pending_h : 904;
    if(!valid_size(W,H)||(commits&&(W!=w||H!=h))){wrong=true;return;}
    w=W;h=H;configured=true;fullscreen=pending_full;
}
static const struct xdg_surface_listener xsl={.configure=ready};
static void topcfg(void *a,struct xdg_toplevel *t,int32_t W,int32_t H,struct wl_array *states){pending_w=W;pending_h=H;pending_full=false;
    uint32_t *state; wl_array_for_each(state,states){if(*state==XDG_TOPLEVEL_STATE_FULLSCREEN)pending_full=true;}
}
static void topclose(void *a,struct xdg_toplevel *t){closed=true;}
static const struct xdg_toplevel_listener tl={.configure=topcfg,.close=topclose};
static void release(void *a,struct wl_buffer *b){((struct buf*)a)->busy=false;}
static const struct wl_buffer_listener bufl={.release=release};
static void done(void *a,struct wl_callback *cb,uint32_t time){wl_callback_destroy(cb);waiting=false;++callbacks;}
static const struct wl_callback_listener cl={.done=done};
static int draw(struct buf *b){
    if(!b->p){
        b->len=(size_t)w*h*4;
        int fd=memfd_create("rodin-marker",MFD_CLOEXEC);if(fd<0)return -1;
        if(ftruncate(fd,(off_t)b->len)<0){close(fd);return -1;}
        b->pixels=mmap(NULL,b->len,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        if(b->pixels==MAP_FAILED){close(fd);return -1;}
        struct wl_shm_pool *pool=wl_shm_create_pool(shm,fd,(int32_t)b->len);close(fd);
        b->p=wl_shm_pool_create_buffer(pool,0,w,h,w*4,WL_SHM_FORMAT_XRGB8888);
        wl_shm_pool_destroy(pool);wl_buffer_add_listener(b->p,&bufl,b);
    }
    for(int y=0;y<h;y++)for(int x=0;x<w;x++)b->pixels[(size_t)y*w+x]=pixel(x,y,w,h,commits);
    wl_surface_attach(s,b->p,0,0);wl_surface_damage(s,0,0,w,h);
    struct wl_callback *cb=wl_surface_frame(s);wl_callback_add_listener(cb,&cl,NULL);
    b->busy=true;waiting=true;wl_surface_commit(s);commits++;last=ms();return 0;
}
// Poll is bounded even for an unresponsive compositor. Honor EAGAIN on flush.
static int pump(int timeout){
    while(wl_display_prepare_read(d)!=0) if(wl_display_dispatch_pending(d)<0)return -1;
    short events=POLLIN;
    if(wl_display_flush(d)<0){if(errno!=EAGAIN){wl_display_cancel_read(d);return -1;}events|=POLLOUT;}
    struct pollfd p={.fd=wl_display_get_fd(d),.events=events};
    int rc=poll(&p,1,timeout);
    if(rc>0&&(p.revents&POLLIN)){if(wl_display_read_events(d)<0)return -1;}
    else wl_display_cancel_read(d);
    if(rc<0 || (rc>0&&(p.revents&(POLLERR|POLLHUP|POLLNVAL))))return -1;
    return wl_display_dispatch_pending(d)<0?-1:0;
}
static void expired(int sig){static const char msg[]="rodin-marker: setup deadline\n";(void)write(STDERR_FILENO,msg,sizeof msg-1);_exit(3);}
static int run(void){
    int rc=3;
    signal(SIGALRM,expired);alarm(9);
    d=wl_display_connect(NULL);if(!d){fprintf(stderr,"rodin-marker: no Wayland display\n");return rc;}
    struct wl_registry *r=wl_display_get_registry(d);wl_registry_add_listener(r,&rl,NULL);
    if(wl_display_roundtrip(d)<0||wl_display_roundtrip(d)<0||!comp||!shm||!shell||!xrgb)goto out;
    for(int j=0;j<NOUTPUT;j++)if(!strcmp(outs[j].name,expect)){
        if(want){wrong=true;goto out;}want=&outs[j];
    }
    if(!want||want->w!=1220||want->h!=2712)goto out;
    s=wl_compositor_create_surface(comp);wl_surface_add_listener(s,&surfl,NULL);
    xs=xdg_wm_base_get_xdg_surface(shell,s);xdg_surface_add_listener(xs,&xsl,NULL);
    struct xdg_toplevel *top=xdg_surface_get_toplevel(xs);xdg_toplevel_add_listener(top,&tl,NULL);
    xdg_toplevel_set_app_id(top,"org.rodin.CageMarker");xdg_toplevel_set_title(top,"Rodin · marcador óptico");
    xdg_toplevel_set_fullscreen(top,want->p);wl_surface_commit(s);
    int64_t deadline=ms()+6500;
    while(ms()<deadline&&!wrong&&!closed&&!removed){
        if(configured&&!waiting&&commits<PHASES&&(!commits||ms()-last>=650)){
            struct buf *b=!bufs[0].busy?&bufs[0]:(!bufs[1].busy?&bufs[1]:NULL);
            if(b&&draw(b)<0)break;
        }
        if(commits==PHASES&&callbacks==PHASES&&entered&&fullscreen&&want->w==1220&&want->h==2712&&ms()-last>=650){rc=0;break;}
        if(pump(50)<0)break;
    }
out:
    alarm(0);
    printf("{\"target\":\"%s\",\"current_mode\":[%d,%d],\"surface\":[%d,%d],\"entered_target\":%s,\"fullscreen\":%s,\"commits\":%d,\"callbacks\":%d,\"wrong_output_or_size\":%s,\"removed\":%s,\"compositor_sequence\":\"%s\",\"physical_scanout\":null}\n",
           expect,want?want->w:0,want?want->h:0,w,h,entered?"true":"false",fullscreen?"true":"false",commits,callbacks,wrong?"true":"false",removed?"true":"false",rc==0?"observed":"not_observed");
    wl_display_disconnect(d);return rc;
}
int main(int argc,char **argv){
    if(argc==5&&!strcmp(argv[1],"--ppm"))return ppm(num(argv[2],2712),num(argv[3],2712),num(argv[4],4));
    if(argc!=3||strcmp(argv[1],"--output")||strncmp(argv[2],"DSI-",4)||!argv[2][4]||strlen(argv[2])>7||strspn(argv[2]+4,"0123456789")!=strlen(argv[2]+4)){fprintf(stderr,"usage: rodin-cage-marker --output DSI-N | --ppm WIDTH HEIGHT PHASE\n");return 2;}
    expect=argv[2];return run();
}
