/* SPDX-License-Identifier: MIT
 * Private test adapter for Qt 5.6 minimalegl's window handle 0. Substitute a
 * real 240x400 EGL pbuffer and observe glReadPixels at actual buffer swaps.
 * No drawing, synthesized RGB, or backing-store substitution in this probe. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>
typedef void *EH;
typedef int EI;
typedef unsigned EB;
enum { NONE=0x3038, SURFTYPE=0x3033, WIN=4, PBUF=1,W=0x3057,H=0x3056 };
static void *sym(const char *n) {void *p=dlsym(RTLD_NEXT,n);if(!p){fprintf(stderr,"missing %s\n",n);_exit(90);}return p;}
EB eglChooseConfig(EH d,const EI *attrs,EH *c,EI size,EI *cnt) {
    EB(*real)(EH,const EI*,EH*,EI,EI*)=sym("eglChooseConfig");EI a[129];int i=0;
    if(!attrs)return real(d,attrs,c,size,cnt);
    for(;i<126 && attrs[i]!=NONE;i+=2){a[i]=attrs[i];a[i+1]=attrs[i+1];if(a[i]==SURFTYPE)a[i+1]=(a[i+1]&~WIN)|PBUF;}
    if(i>=126)_exit(91);
    a[i]=NONE;return real(d,a,c,size,cnt);
}
EH eglCreateWindowSurface(EH d,EH c,EH win,const EI *attrs) {
    (void)attrs;(void)win;EH(*create)(EH,EH,const EI*)=sym("eglCreatePbufferSurface");
    const EI pa[]={W,240,H,400,NONE};return create(d,c,pa);
}
EB eglSwapBuffers(EH d,EH s) {
    EB(*real)(EH,EH)=sym("eglSwapBuffers");static unsigned frames,done;
    if(!done && ++frames<80) {
        EH lib=dlopen("libGLESv2.so.2",RTLD_LAZY);
        if(lib){void(*readpixels)(int,int,int,int,unsigned,unsigned,void*)=dlsym(lib,"glReadPixels");
        const unsigned char *(*glname)(unsigned)=dlsym(lib,"glGetString");
        if(readpixels && glname) {
          const unsigned char *r=glname(0x1F01);
          if(frames==1)fprintf(stderr,"GL_RENDERER=%s\n",r?(const char*)r:"none");
          static unsigned char pix[400][240][4];
          readpixels(0,0,240,400,0x1908,0x1401,pix);
          unsigned blue=0,warm=0;
          for(int y=0;y<400;y++)for(int x=0;x<240;x++){
            unsigned char *p=pix[y][x];
            if(p[2]>70 && p[1]>40 && p[0]<70) blue++;
            if(p[0]>200 && p[1]>140 && p[2]<110) warm++;
          }
          if(blue>2000 && warm>1200){
            FILE *f=fopen("/run/user/observed.ppm","wb");
            if(f){fprintf(f,"P6\n240 400\n255\n");for(int y=399;y>=0;y--)for(int x=0;x<240;x++)fwrite(pix[y][x],1,3,f);
              if(!fclose(f)){done=1;fprintf(stderr,"GL_READBACK_MATCH: blue=%u warm=%u frame=%u\n",blue,warm,frames);}}
          }
        } dlclose(lib);}
    }
    return real(d,s);
}
