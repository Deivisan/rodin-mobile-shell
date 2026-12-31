/* SPDX-License-Identifier: MIT
 * First Mir/Wayland gate: render a real solid-color xdg_toplevel SHM surface,
 * require compositor configure AND wl_surface.frame callback. No input or DRM.
 */
#define _GNU_SOURCE
#include <wayland-client.h>
#include "xdg-shell-client-protocol.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <sys/mman.h>
#include <unistd.h>

enum { W = 128, H = 192, STRIDE = W * 4 };
struct client {
    struct wl_compositor *compositor;
    struct wl_shm *shm;
    struct xdg_wm_base *wm;
    struct wl_surface *surface;
    struct wl_buffer *buffer;
    int configured, framed;
};
static void ping(void *d, struct xdg_wm_base *wm, uint32_t serial) {
    (void)d; xdg_wm_base_pong(wm, serial);
}
static const struct xdg_wm_base_listener wm_listener = { .ping=ping };
static void global(void *data, struct wl_registry *r, uint32_t id, const char *iface, uint32_t version) {
    struct client *c=data;
    (void)version;
    if (!strcmp(iface,"wl_compositor")) c->compositor=wl_registry_bind(r,id,&wl_compositor_interface,1);
    else if (!strcmp(iface,"wl_shm")) c->shm=wl_registry_bind(r,id,&wl_shm_interface,1);
    else if (!strcmp(iface,"xdg_wm_base")) c->wm=wl_registry_bind(r,id,&xdg_wm_base_interface,1);
}
static void removed(void *d, struct wl_registry *r, uint32_t id) {(void)d;(void)r;(void)id;}
static const struct wl_registry_listener reg_listener = { .global=global,.global_remove=removed };
static void frame(void *data, struct wl_callback *cb, uint32_t at) {
    struct client *c=data; (void)at;
    c->framed=1; wl_callback_destroy(cb);
}
static const struct wl_callback_listener frame_listener = { .done=frame };
static void config(void *data, struct xdg_surface *surface, uint32_t serial) {
    struct client *c=data;
    xdg_surface_ack_configure(surface,serial);
    if (!c->configured) {
        c->configured=1;
        wl_surface_attach(c->surface,c->buffer,0,0);
        wl_surface_damage(c->surface,0,0,W,H);
        struct wl_callback *cb=wl_surface_frame(c->surface);
        wl_callback_add_listener(cb,&frame_listener,c);
        wl_surface_commit(c->surface);
    }
}
static const struct xdg_surface_listener xdg_listener = { .configure=config };
static void top_config(void *d,struct xdg_toplevel *t,int32_t w,int32_t h,struct wl_array *a)
{(void)d;(void)t;(void)w;(void)h;(void)a;}
static void top_close(void *d,struct xdg_toplevel *t){(void)d;(void)t;}
static const struct xdg_toplevel_listener top_listener = {.configure=top_config,.close=top_close};

int main(int argc,char **argv) {
    if (argc!=2 || (strcmp(argv[1],"rodin-probe-a") && strcmp(argv[1],"rodin-probe-b"))) return 2;
    struct client c={0};
    struct wl_display *d=wl_display_connect(NULL); if(!d) return 3;
    struct wl_registry *r=wl_display_get_registry(d); wl_registry_add_listener(r,&reg_listener,&c);
    if(wl_display_roundtrip(d)<0 || !c.compositor || !c.shm || !c.wm) return 4;
    xdg_wm_base_add_listener(c.wm,&wm_listener,&c);
    int fd=memfd_create("rodin-mir-shm",MFD_CLOEXEC);
    if(fd<0 || ftruncate(fd,STRIDE*H)<0) return 5;
    uint32_t *pixels=mmap(NULL,STRIDE*H,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    if(pixels==MAP_FAILED) return 6;
    for(int i=0;i<W*H;i++) pixels[i]=!strcmp(argv[1],"rodin-probe-a")?0xff159f82:0xfffc8e35;
    struct wl_shm_pool *pool=wl_shm_create_pool(c.shm,fd,STRIDE*H);
    c.buffer=wl_shm_pool_create_buffer(pool,0,W,H,STRIDE,WL_SHM_FORMAT_XRGB8888);
    wl_shm_pool_destroy(pool); close(fd);
    c.surface=wl_compositor_create_surface(c.compositor);
    struct xdg_surface *s=xdg_wm_base_get_xdg_surface(c.wm,c.surface);
    xdg_surface_add_listener(s,&xdg_listener,&c);
    struct xdg_toplevel *t=xdg_surface_get_toplevel(s);
    xdg_toplevel_add_listener(t,&top_listener,&c);
    xdg_toplevel_set_title(t,argv[1]); xdg_toplevel_set_app_id(t,argv[1]);
    wl_surface_commit(c.surface);
    while(!c.framed && wl_display_dispatch(d)>=0) {}
    if(!c.configured || !c.framed) return 7;
    printf("FRAME_OK %s\n",argv[1]); fflush(stdout);
    /* Keep both mapped concurrently; the outer gate terminates the test. */
    sleep(2);
    xdg_toplevel_destroy(t); xdg_surface_destroy(s); wl_surface_destroy(c.surface);
    wl_buffer_destroy(c.buffer); munmap(pixels,STRIDE*H); wl_display_disconnect(d);
}
