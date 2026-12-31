// SPDX-License-Identifier: MIT
// No compositor, renderer, display server socket, or device is started.
#include <drm_fourcc.h>
#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>
#include <wayland-client.h>
#include <wayland-server-core.h>
#include <wlr/types/wlr_buffer.h>
#include <wlr/types/wlr_single_pixel_buffer_v1.h>

#include "single-pixel-buffer-client.h"

#define CHECK(test) do { if (!(test)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #test); exit(1); } } while (0)

struct client_state {
  struct wp_single_pixel_buffer_manager_v1 *manager;
  unsigned count;
  unsigned releases;
};
static void global(void *data, struct wl_registry *r, uint32_t id, const char *interface, uint32_t version) {
  struct client_state *s = data;
  if (strcmp(interface, "wp_single_pixel_buffer_manager_v1") != 0) return;
  CHECK(version == 1);
  s->count++;
  s->manager = wl_registry_bind(r, id, &wp_single_pixel_buffer_manager_v1_interface, 1);
}
static void remove_global(void *data, struct wl_registry *r, uint32_t id) {
  (void)data; (void)r; (void)id;
}
static const struct wl_registry_listener registry_listener = {global, remove_global};
static void released(void *data, struct wl_buffer *b) {
  (void)b;
  ((struct client_state *)data)->releases++;
}
static const struct wl_buffer_listener buffer_listener = {.release = released};

struct control {
  uint32_t buf_id, transparent_id;
};
static int client_run(int wire, int control) {
  struct wl_display *d = wl_display_connect_to_fd(wire);
  CHECK(d);
  struct client_state s = {0};
  struct wl_registry *registry = wl_display_get_registry(d);
  CHECK(wl_registry_add_listener(registry, &registry_listener, &s) == 0);
  CHECK(wl_display_roundtrip(d) >= 0);
  if (s.count != 1 || s.manager == NULL) {
    fprintf(stderr, "FAIL: expected exactly one single-pixel v1 global\n");
    close(control);
    wl_registry_destroy(registry);
    wl_display_disconnect(d);
    return 4;
  }

  struct wl_buffer *r = wp_single_pixel_buffer_manager_v1_create_u32_rgba_buffer(s.manager,
    UINT32_MAX, UINT32_C(0x80808080), 0, UINT32_MAX);
  struct wl_buffer *t = wp_single_pixel_buffer_manager_v1_create_u32_rgba_buffer(s.manager, 0, 0, 0, 0);
  CHECK(r && t);
  CHECK(wl_buffer_add_listener(r, &buffer_listener, &s) == 0);
  CHECK(wl_buffer_add_listener(t, &buffer_listener, &s) == 0);
  // A buffer is independent of the factory once created.
  wp_single_pixel_buffer_manager_v1_destroy(s.manager);
  CHECK(wl_display_roundtrip(d) >= 0);
  struct control request = {wl_proxy_get_id((struct wl_proxy *)r), wl_proxy_get_id((struct wl_proxy *)t)};
  CHECK(send(control, &request, sizeof(request), 0) == sizeof(request));

  // Server unlock emits one release per buffer, even after factory teardown.
  while (s.releases < 2) CHECK(wl_display_dispatch(d) >= 0);
  CHECK(s.releases == 2);
  wl_buffer_destroy(r);
  wl_buffer_destroy(t);
  CHECK(wl_display_roundtrip(d) >= 0);
  CHECK(send(control, &request, sizeof(request), 0) == sizeof(request));
  close(control);
  wl_registry_destroy(registry);
  wl_display_disconnect(d);
  return 0;
}

static void inspect(struct wl_client *client, uint32_t id, uint32_t red, uint32_t green, uint32_t alpha,
                    const unsigned char expected[4]) {
  struct wl_resource *res = wl_client_get_object(client, id);
  CHECK(res);
  struct wlr_buffer *b = wlr_buffer_try_from_resource(res);
  CHECK(b && b->width == 1 && b->height == 1);
  struct wlr_single_pixel_buffer_v1 *px = wlr_single_pixel_buffer_v1_try_from_buffer(b);
  CHECK(px && px->r == red && px->g == green && px->b == 0 && px->a == alpha);
  void *data = NULL;
  uint32_t format = 0;
  size_t stride = 0;
  CHECK(!wlr_buffer_begin_data_ptr_access(b, WLR_BUFFER_DATA_PTR_ACCESS_WRITE, &data, &format, &stride));
  CHECK(wlr_buffer_begin_data_ptr_access(b, WLR_BUFFER_DATA_PTR_ACCESS_READ, &data, &format, &stride));
  CHECK(format == DRM_FORMAT_ARGB8888 && stride == 4 && memcmp(data, expected, 4) == 0);
  wlr_buffer_end_data_ptr_access(b);
  wlr_buffer_unlock(b);
}
static struct control next_request(struct wl_display *d, int fd) {
  struct wl_event_loop *loop = wl_display_get_event_loop(d);
  struct pollfd pfds[] = {{wl_event_loop_get_fd(loop), POLLIN, 0}, {fd, POLLIN, 0}};
  for (;;) {
    int count = poll(pfds, 2, 2000);
    if (count < 0 && errno == EINTR) continue;
    CHECK(count > 0);
    if (pfds[1].revents & (POLLIN | POLLHUP)) {
      struct control result = {0};
      ssize_t n = recv(fd, &result, sizeof(result), 0);
      CHECK(n == 0 || n == sizeof(result));
      return result;
    }
    CHECK(wl_event_loop_dispatch(loop, 0) == 0);
    wl_display_flush_clients(d);
  }
}
int main(int argc, char **argv) {
  bool negative = argc == 2 && strcmp(argv[1], "--without-global") == 0;
  CHECK(argc == 1 || negative);
  // Process-only watchdog, not a device watchdog.
  alarm(6);
  int wire[2], control[2];
  CHECK(socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, wire) == 0);
  CHECK(socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0, control) == 0);
  pid_t pid = fork();
  CHECK(pid >= 0);
  if (pid == 0) {
    close(wire[0]); close(control[0]); alarm(5);
    _exit(client_run(wire[1], control[1]));
  }
  close(wire[1]); close(control[1]);
  struct wl_display *display = wl_display_create();
  CHECK(display);
  if (!negative) CHECK(wlr_single_pixel_buffer_manager_v1_create(display));
  struct wl_client *wl = wl_client_create(display, wire[0]);
  CHECK(wl);
  struct control first = next_request(display, control[0]);
  if (!negative) {
    CHECK(first.buf_id && first.transparent_id);
    const unsigned char opaque[] = {0, 0x80, 0xff, 0xff};
    const unsigned char transparent[] = {0, 0, 0, 0};
    inspect(wl, first.buf_id, UINT32_MAX, UINT32_C(0x80808080), UINT32_MAX, opaque);
    inspect(wl, first.transparent_id, 0, 0, 0, transparent);
    wl_display_flush_clients(display);
    struct control second = next_request(display, control[0]);
    CHECK(second.buf_id == first.buf_id && second.transparent_id == first.transparent_id);
    CHECK(wl_client_get_object(wl, first.buf_id) == NULL);
    CHECK(wl_client_get_object(wl, first.transparent_id) == NULL);
  }
  close(control[0]);
  int status;
  CHECK(waitpid(pid, &status, 0) == pid && WIFEXITED(status));
  wl_display_destroy_clients(display);
  wl_display_destroy(display);
  if (negative) {
    CHECK(!first.buf_id && WEXITSTATUS(status) == 4);
    puts("PASS negative: client refused missing manager before allocating buffers");
  } else {
    CHECK(WEXITSTATUS(status) == 0);
    puts("PASS wire: advertised v1, bind, opaque/transparent 1x1 RGBA, read-only data, release, manager/buffer teardown");
  }
  return 0;
}
