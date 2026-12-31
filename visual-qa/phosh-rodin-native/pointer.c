/* SPDX-License-Identifier: MIT */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <wayland-client.h>
#include "pointer-protocol.h"

static struct zwlr_virtual_pointer_manager_v1 *manager;
static struct wl_seat *seat;

static void global(void *unused, struct wl_registry *registry, uint32_t id,
                   const char *iface, uint32_t version)
{
    (void)unused;
    (void)version;
    if (!strcmp(iface, "zwlr_virtual_pointer_manager_v1"))
        manager = wl_registry_bind(registry, id, &zwlr_virtual_pointer_manager_v1_interface, 1);
    if (!strcmp(iface, "wl_seat") && !seat)
        seat = wl_registry_bind(registry, id, &wl_seat_interface, 1);
}
static void remove_global(void *unused, struct wl_registry *registry, uint32_t id)
{
    (void)unused; (void)registry; (void)id;
}
static const struct wl_registry_listener listeners = { global, remove_global };

static uint32_t now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint32_t) (ts.tv_sec * 1000 + ts.tv_nsec / 1000000);
}
static void nap(long ms)
{
    struct timespec ts = {ms / 1000, (ms % 1000) * 1000000};
    nanosleep(&ts, NULL);
}
static uint32_t coord(const char *s)
{
    char *end;
    unsigned long v = strtoul(s, &end, 10);
    if (s == end || *end || v > 16384) exit(2);
    return v;
}
int main(int argc, char **argv)
{
    /* Never target the main seat or current desktop. */
    const char *name = getenv("WAYLAND_DISPLAY");
    const char *runtime = getenv("XDG_RUNTIME_DIR");
    if (!name || strcmp(name, "rodin-phosh-headless") ||
        !runtime || strcmp(runtime, "/phosh-runtime") || (argc != 5 && argc != 7))
        return 2;

    uint32_t w = coord(argv[1]), h = coord(argv[2]), x = coord(argv[3]), y = coord(argv[4]);
    if (!w || !h || x >= w || y >= h) return 2;
    uint32_t bx = argc == 7 ? coord(argv[5]) : x, by = argc == 7 ? coord(argv[6]) : y;
    if (bx >= w || by >= h) return 2;

    struct wl_display *display = wl_display_connect(name);
    if (!display) return 3;
    struct wl_registry *registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &listeners, NULL);
    if (wl_display_roundtrip(display) < 0 || !manager) return 4;
    struct zwlr_virtual_pointer_v1 *p = zwlr_virtual_pointer_manager_v1_create_virtual_pointer(manager, seat);
    if (wl_display_roundtrip(display) < 0) return 5;
    nap(300);
    uint32_t t = now_ms();
    zwlr_virtual_pointer_v1_motion_absolute(p, t, x, y, w, h);
    zwlr_virtual_pointer_v1_frame(p);
    if (wl_display_roundtrip(display) < 0) return 5;
    nap(300);
    zwlr_virtual_pointer_v1_button(p, now_ms(), 0x110, 1);
    zwlr_virtual_pointer_v1_frame(p);
    if (wl_display_roundtrip(display) < 0) return 5;
    nap(250);
    if (argc == 7)
        for (int step = 1; step <= 10; step++) {
            uint32_t tx = ((10 - step) * x + step * bx) / 10;
            uint32_t ty = ((10 - step) * y + step * by) / 10;
            zwlr_virtual_pointer_v1_motion_absolute(p, now_ms(), tx, ty, w, h);
            zwlr_virtual_pointer_v1_frame(p);
            wl_display_flush(display);
            nap(17);
        }
    zwlr_virtual_pointer_v1_button(p, now_ms(), 0x110, 0);
    zwlr_virtual_pointer_v1_frame(p);
    int status = wl_display_roundtrip(display) < 0;
    nap(300);
    zwlr_virtual_pointer_v1_destroy(p);
    wl_registry_destroy(registry);
    wl_display_disconnect(display);
    return status;
}
