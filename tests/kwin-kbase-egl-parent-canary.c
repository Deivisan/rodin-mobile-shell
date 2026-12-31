/* SPDX-License-Identifier: GPL-2.0-or-later */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <gbm.h>
#include <xf86drm.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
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

/*
 * Real hardware GLES and a LINEAR GBM BO, not UDMABUF/llvmpipe.
 * The only parent operation is async import probe; no surface/scanout/KMS.
 * The operator must pin the live Mesa-kbase prefix and keep the owner parent running.
 */
static EGLDisplay ed=EGL_NO_DISPLAY;
static EGLContext ec=EGL_NO_CONTEXT;
static EGLSurface es=EGL_NO_SURFACE;
static struct gbm_device *gbm;
static int card=-1;
static PFNEGLCREATEIMAGEKHRPROC create_image;
static PFNEGLDESTROYIMAGEKHRPROC destroy_image;
static PFNGLEGLIMAGETARGETTEXTURE2DOESPROC image_texture;
static bool match_color(const GLubyte *p, int r,int g,int b){
    return abs((int)p[0]-r)<=3 && abs((int)p[1]-g)<=3 && abs((int)p[2]-b)<=3;
}
static bool init_gpu(void){
    struct stat st;
    card=open("/dev/dri/card0",O_RDWR|O_CLOEXEC|O_NOCTTY);
    if(card<0){perror("card0 open");return false;}
    if(fstat(card,&st)<0||!S_ISCHR(st.st_mode)||major(st.st_rdev)!=226||minor(st.st_rdev)!=0||drmIsMaster(card)!=0){
        fprintf(stderr,"card0 identity/master gate failed\n");return false;
    }
    puts("CARD0_NOT_DRM_MASTER");
    gbm=gbm_create_device(card);if(!gbm){fprintf(stderr,"GBM device failed\n");return false;}
    PFNEGLGETPLATFORMDISPLAYEXTPROC get_display=(void*)eglGetProcAddress("eglGetPlatformDisplayEXT");
    if(!get_display)return false;
    ed=get_display(EGL_PLATFORM_GBM_KHR,gbm,NULL);
    EGLint major_e,minor_e;
    if(ed==EGL_NO_DISPLAY||!eglInitialize(ed,&major_e,&minor_e)||!eglBindAPI(EGL_OPENGL_ES_API)){
        fprintf(stderr,"EGL GBM init failed: 0x%x\n",eglGetError());return false;
    }
    const char *ext=eglQueryString(ed,EGL_EXTENSIONS);
    if(!ext||!strstr(ext,"EGL_EXT_image_dma_buf_import")||!strstr(ext,"EGL_EXT_image_dma_buf_import_modifiers")){
        fprintf(stderr,"DMA-BUF modifier EGL extensions unavailable\n");return false;
    }
    EGLConfig cfg;EGLint n=0;
    const EGLint cfg_attrib[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
    if(!eglChooseConfig(ed,cfg_attrib,&cfg,1,&n)||n!=1)return false;
    const EGLint ctx[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
    ec=eglCreateContext(ed,cfg,EGL_NO_CONTEXT,ctx);
    if(ec==EGL_NO_CONTEXT){fprintf(stderr,"EGL context: 0x%x\n",eglGetError());return false;}
    if(!strstr(ext,"EGL_KHR_surfaceless_context")){
        const EGLint surf[]={EGL_WIDTH,1,EGL_HEIGHT,1,EGL_NONE};
        es=eglCreatePbufferSurface(ed,cfg,surf);
        if(es==EGL_NO_SURFACE){fprintf(stderr,"EGL pbuffer: 0x%x\n",eglGetError());return false;}
    }
    if(!eglMakeCurrent(ed,es,es,ec)){fprintf(stderr,"EGL make current: 0x%x\n",eglGetError());return false;}
    const char*r=(const char*)glGetString(GL_RENDERER);
    printf("GL_RENDERER=%s\n",r?r:"NULL");
    if(!r||!strstr(r,"Mali-G720")||strstr(r,"llvmpipe")||strstr(r,"softpipe"))return false;
    create_image=(void*)eglGetProcAddress("eglCreateImageKHR");
    destroy_image=(void*)eglGetProcAddress("eglDestroyImageKHR");
    image_texture=(void*)eglGetProcAddress("glEGLImageTargetTexture2DOES");
    return create_image&&destroy_image&&image_texture&&drmIsMaster(card)==0;
}

static void cleanup_gpu(void){
    if(ed!=EGL_NO_DISPLAY){
       eglMakeCurrent(ed,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
       if(es!=EGL_NO_SURFACE)eglDestroySurface(ed,es);
       if(ec!=EGL_NO_CONTEXT)eglDestroyContext(ed,ec);
       eglTerminate(ed);
    }
    if(gbm)gbm_device_destroy(gbm);
    if(card>=0)close(card);
}

static int canary(struct probe*p,uint32_t fmt,const char*label){
    int rc=1,fd=-1;GLuint tex=0,fbo=0;EGLImageKHR img=EGL_NO_IMAGE_KHR;
    uint64_t linear=DRM_FORMAT_MOD_LINEAR;
    // GBM rejects explicit modifiers combined with GBM_BO_USE_LINEAR (EINVAL).
    // Match KWin's allocateDmaBuf: request explicit modifier 0 + RENDERING only.
    struct gbm_bo *bo=gbm_bo_create_with_modifiers2(gbm,WIDTH,HEIGHT,fmt,&linear,1,GBM_BO_USE_RENDERING);
    if(!bo){fprintf(stderr,"%s linear GBM allocate failed: %s\n",label,strerror(errno));return 1;}
    const uint64_t mod=gbm_bo_get_modifier(bo);
    const uint32_t pitch=gbm_bo_get_stride_for_plane(bo,0),off=gbm_bo_get_offset(bo,0);
    if(mod!=DRM_FORMAT_MOD_LINEAR||gbm_bo_get_plane_count(bo)!=1||pitch<STRIDE||pitch>4096||gbm_bo_get_format(bo)!=fmt){
        fprintf(stderr,"%s unexpected BO plane/format/modifier/stride\n",label);goto out;
    }
    fd=gbm_bo_get_fd_for_plane(bo,0);if(fd<0){perror("gbm fd export");goto out;}
    const EGLint attrs[]={EGL_WIDTH,WIDTH,EGL_HEIGHT,HEIGHT,EGL_LINUX_DRM_FOURCC_EXT,(EGLint)fmt,
        EGL_DMA_BUF_PLANE0_FD_EXT,fd,EGL_DMA_BUF_PLANE0_OFFSET_EXT,(EGLint)off,
        EGL_DMA_BUF_PLANE0_PITCH_EXT,(EGLint)pitch,EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT,0,
        EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT,0,EGL_NONE};
    img=create_image(ed,EGL_NO_CONTEXT,EGL_LINUX_DMA_BUF_EXT,NULL,attrs);
    if(img==EGL_NO_IMAGE_KHR){fprintf(stderr,"%s EGLImage import: 0x%x\n",label,eglGetError());goto out;}
    glGenTextures(1,&tex);glBindTexture(GL_TEXTURE_2D,tex);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    image_texture(GL_TEXTURE_2D,img);
    glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
    if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE||glGetError()!=GL_NO_ERROR){
        fprintf(stderr,"%s incomplete FBO\n",label);goto out;
    }
    glDisable(GL_DITHER);
    glViewport(0,0,WIDTH,HEIGHT);
    GLubyte a[4],b[4];
    glClearColor(1,0,0,1);glClear(GL_COLOR_BUFFER_BIT);glFinish();glReadPixels(32,32,1,1,GL_RGBA,GL_UNSIGNED_BYTE,a);
    glClearColor(0,1,0,1);glClear(GL_COLOR_BUFFER_BIT);glFinish();glReadPixels(32,32,1,1,GL_RGBA,GL_UNSIGNED_BYTE,b);
    if(glGetError()!=GL_NO_ERROR||!match_color(a,255,0,0)||!match_color(b,0,255,0)||drmIsMaster(card)!=0){
        fprintf(stderr,"%s pixel/master gate failed\n",label);goto out;
    }
    // Explicit completion before sending FD, because kbase native fence fd may be absent.
    struct zwp_linux_buffer_params_v1*params=zwp_linux_dmabuf_v1_create_params(p->dmabuf);
    if(!params)goto out;
    struct ack ack={0};
    zwp_linux_buffer_params_v1_add_listener(params,&params_listener,&ack);
    zwp_linux_buffer_params_v1_add(params,fd,0,off,pitch,0,0);
    zwp_linux_buffer_params_v1_create(params,WIDTH,HEIGHT,fmt,0);
    for(int i=0;i<3&&!ack.done;i++){if(wl_display_roundtrip(p->display)<0)break;}
    printf("%s %dx%d pitch=%u offset=%u modifier=LINEAR pixels=RED_GREEN glFinish=PASS async=%s\n",label,WIDTH,HEIGHT,pitch,off,ack.done?(ack.ok?"CREATED":"FAILED"):"NO_ACK");
    if(ack.buffer)wl_buffer_destroy(ack.buffer);
    zwp_linux_buffer_params_v1_destroy(params);
    if(wl_display_roundtrip(p->display)>=0&&ack.done&&ack.ok&&drmIsMaster(card)==0)rc=0;
out:
    glBindFramebuffer(GL_FRAMEBUFFER,0);
    if(fbo)glDeleteFramebuffers(1,&fbo);
    if(tex)glDeleteTextures(1,&tex);
    if(img!=EGL_NO_IMAGE_KHR)destroy_image(ed,img);
    if(fd>=0)close(fd);
    gbm_bo_destroy(bo);
    return rc;
}
int main(int argc,char**argv){
    const bool check=argc==2&&!strcmp(argv[1],"--check-only");
    if(argc>2||(argc==2&&!check))return 2;
    struct probe p={0};int rc=1;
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
    if(!init_gpu())goto out;
    // Stop after first failure; no scanout, no parent surface, no substitutions.
    if(canary(&p,DRM_FORMAT_ARGB8888,"AR24")||canary(&p,DRM_FORMAT_XRGB8888,"XR24"))goto out;
    rc=0;
out:
    cleanup_gpu();
    if(p.feedback)zwp_linux_dmabuf_feedback_v1_destroy(p.feedback);
    if(p.dmabuf)zwp_linux_dmabuf_v1_destroy(p.dmabuf);
    if(r)wl_registry_destroy(r);
    if(p.table)munmap((void*)p.table,p.table_size);
    wl_display_disconnect(p.display);
    return rc;
}
