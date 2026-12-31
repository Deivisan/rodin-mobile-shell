/* SPDX-License-Identifier: MIT
 * Tiny userspace-only IPC test: real Sailfish libwayland server/client, private
 * inherited socketpair; no GPU, display, filesystem socket, or input devices. */
#include <wayland-client.h>
#include <wayland-server-core.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static void found(void *data, struct wl_registry *r, uint32_t name,
                  const char *iface, uint32_t version) {
    (void)r; (void)name;
    if (strcmp(iface,"wl_shm")==0 && version >= 1) *(int *)data=1;
}
static void gone(void *d, struct wl_registry *r, uint32_t n) {(void)d;(void)r;(void)n;}
static const struct wl_registry_listener listener={found,gone};
static int client(int fd) {
    struct wl_display *c=wl_display_connect_to_fd(fd);
    if (!c) return 2;
    struct wl_registry *r=wl_display_get_registry(c);
    int seen=0;
    if (!r || wl_registry_add_listener(r,&listener,&seen) || wl_display_roundtrip(c)<0) return 3;
    wl_registry_destroy(r);
    wl_display_disconnect(c);
    return seen?0:4;
}
int main(void) {
    int fds[2],status=0;
    if (socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,fds)) return 1;
    pid_t pid=fork();
    if(pid < 0) return 1;
    if(pid == 0) {close(fds[0]);_exit(client(fds[1]));}
    close(fds[1]);
    struct wl_display *s=wl_display_create();
    if(!s || wl_display_init_shm(s)<0 || !wl_client_create(s,fds[0])) return 5;
    for(int i=0;i<40;i++) {
        if(wl_event_loop_dispatch(wl_display_get_event_loop(s),100)<0) break;
        wl_display_flush_clients(s);
        if(waitpid(pid,&status,WNOHANG)==pid) {
            wl_display_destroy_clients(s);wl_display_destroy(s);
            if (!WIFEXITED(status) || WEXITSTATUS(status)) return 6;
            puts("PASS: private wl_display.sync and registry round-trip; wl_shm observed");
            return 0;
        }
    }
    kill(pid,SIGKILL); waitpid(pid,NULL,0);return 7;
}
