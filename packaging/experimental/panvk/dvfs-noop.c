/* SPDX-License-Identifier: MIT */
/* Rodin experimental prefix: leave GPU and memory policy entirely to host. */
#include "panvk_kbase_dvfs.h"
#include <stddef.h>
void panvk_kbase_configure_dvfs(const char *p) { (void)p; }
struct panvk_kbase_dvfs_state *panvk_kbase_dvfs_create(const char *p, uint32_t id) {
   (void)p; (void)id; return NULL;
}
void panvk_kbase_dvfs_register_queue(struct panvk_kbase_dvfs_state *s, void *c,
                                    panvk_kbase_dvfs_busy_fn f) {
   (void)s; (void)c; (void)f;
}
void panvk_kbase_dvfs_unregister_queue(struct panvk_kbase_dvfs_state *s, void *c) {
   (void)s; (void)c;
}
void panvk_kbase_dvfs_notify_active(struct panvk_kbase_dvfs_state *s) { (void)s; }
void panvk_kbase_dvfs_notify_present(struct panvk_kbase_dvfs_state *s) { (void)s; }
void panvk_kbase_dvfs_destroy(struct panvk_kbase_dvfs_state *s) { (void)s; }
