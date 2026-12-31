// SPDX-License-Identifier: MIT
// Optional wvkbd wl_output.name selector, for both sizing probe and keyboard.
#ifndef RODIN_OUTPUT_H
#define RODIN_OUTPUT_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wayland-client.h>
struct rodin_out {
    uint32_t global;
    struct wl_output *out;
    bool wanted;
    struct rodin_out *next;
};
static const char *rodin_wanted_name;
static struct rodin_out *rodin_outputs;

static void rodin_geometry(void *d, struct wl_output *o, int32_t x, int32_t y, int32_t w, int32_t h,
                           int32_t sub, const char *make, const char *model, int32_t tr) {}
static void rodin_mode(void *d, struct wl_output *o, uint32_t f, int32_t w, int32_t h, int32_t r) {}
static void rodin_done(void *d, struct wl_output *o) {}
static void rodin_scale(void *d, struct wl_output *o, int32_t s) {}
static void rodin_name(void *d, struct wl_output *o, const char *name) {
    ((struct rodin_out *)d)->wanted = rodin_wanted_name && strcmp(name, rodin_wanted_name) == 0;
}
static void rodin_desc(void *d, struct wl_output *o, const char *s) {}
static const struct wl_output_listener rodin_out_listener = {
    .geometry = rodin_geometry, .mode = rodin_mode, .done = rodin_done, .scale = rodin_scale,
    .name = rodin_name, .description = rodin_desc
};

static void rodin_add(struct wl_registry *reg, uint32_t id, uint32_t version) {
    if (!rodin_wanted_name || version < WL_OUTPUT_NAME_SINCE_VERSION) return;
    struct rodin_out *entry = calloc(1, sizeof(*entry));
    if (!entry) { perror("wvkbd-rodin output"); exit(1); }
    entry->global = id;
    entry->out = wl_registry_bind(reg, id, &wl_output_interface, WL_OUTPUT_NAME_SINCE_VERSION);
    if (!entry->out || wl_output_add_listener(entry->out, &rodin_out_listener, entry) == -1) {
        fputs("wvkbd-rodin: could not bind output\n", stderr); exit(1);
    }
    entry->next = rodin_outputs; rodin_outputs = entry;
}
static struct wl_output *rodin_target(void) {
    if (!rodin_wanted_name) return NULL; // stock behavior outside the Rodin session
    struct wl_output *selected = NULL;
    for (struct rodin_out *e = rodin_outputs; e; e = e->next) {
        if (!e->wanted) continue;
        if (selected) { fputs("wvkbd-rodin: ambiguous output\n", stderr); exit(1); }
        selected = e->out;
    }
    if (!selected) { fputs("wvkbd-rodin: requested output missing\n", stderr); exit(1); }
    return selected;
}
static void rodin_remove(uint32_t id) {
    struct rodin_out **link = &rodin_outputs;
    while (*link) {
        struct rodin_out *e = *link;
        if (e->global != id) { link = &e->next; continue; }
        bool target_lost = e->wanted;
        *link = e->next; wl_output_release(e->out); free(e);
        if (target_lost) { fputs("wvkbd-rodin: requested output disconnected\n", stderr); exit(1); }
        return;
    }
}
#endif
