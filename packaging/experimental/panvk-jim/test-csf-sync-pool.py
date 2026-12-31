#!/usr/bin/env python3
"""Test exact added pooled sync guard and cell initializer, not GPU behavior."""
import os
from pathlib import Path
import subprocess
import tempfile

patch = Path(__file__).with_name("guard-csf-sync-pool.patch").read_text()
post = "\n".join(x[1:] for x in patch.splitlines()
                 if x.startswith(" ") or (x.startswith("+") and not x.startswith("+++")))
guard = post[post.index("   /* A private pool BO"):post.index("   result = init_render_desc_ringbuf")]
cell = post[post.index("   syncobjs_cpu[subqueue] ="):post.index("\n\n   if (subqueue != PANVK_SUBQUEUE_COMPUTE)")]
preamble = r'''
#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <stdalign.h>
#include <string.h>
#include <limits.h>
enum { VK_SUCCESS = 0, VK_ERROR_MEMORY_MAP_FAILED = -5 };
struct panvk_cs_sync64 { uint64_t seqno; uint32_t error; uint32_t pad; };
struct bo { uint64_t size; };
struct panvk_priv_bo { struct bo *bo; struct { void *host; } addr; };
struct mem { struct panvk_priv_bo *backing; unsigned offset; };
struct queue { struct mem syncobjs; };
struct alloc { unsigned alignment; size_t size; };
static unsigned freed, writes;
static struct panvk_priv_bo *panvk_priv_mem_bo(struct mem m) { return m.backing; }
static uint64_t pan_kmod_bo_size(struct bo *p) { return p->size; }
static void panvk_pool_free_mem(struct mem *m) { memset(m, 0, sizeof *m); freed++; }
static int panvk_errorf(void *dev, int err, const char *msg)
{
  assert(dev == NULL && msg != NULL);
  return err;
}
static size_t last_abs_offset;
static void *panvk_priv_mem_write_end(struct mem m, size_t off, size_t len)
{
  assert(m.backing && off == writes * sizeof(struct panvk_cs_sync64));
  assert(len == sizeof(struct panvk_cs_sync64));
  last_abs_offset = m.offset+off;
  writes++;
  return NULL;
}
static void initialize_cell(struct queue *queue, unsigned subqueue,
                            struct panvk_cs_sync64 *syncobjs_cpu) {
'''
middle = r'''
}
static int initialize(struct queue *queue, struct alloc alloc_info) {
  void *dev = NULL;
'''
suffix = r'''
  for (unsigned i = 0; i < 3; i++) initialize_cell(queue, i, syncobjs_cpu);
  return VK_SUCCESS;
}
static void sentinel(const uint8_t *data, size_t n) {
  for (size_t i = 0; i < n; i++) assert(data[i] == 0xa7);
}
int main(void) {
  alignas(64) uint8_t arena[384];
  memset(arena, 0xa7, sizeof arena);
  struct alloc info = {64, 64*3};
  struct bo b = {sizeof arena};
  struct panvk_priv_bo p = {&b, {NULL}};
  struct queue q;
  // NULL mapping, including nonzero pool offset, must not be dereferenced.
  q = (struct queue){{&p, 64}};
  assert(initialize(&q, info) == VK_ERROR_MEMORY_MAP_FAILED && freed == 1 && !q.syncobjs.backing);
  // Oversized offset must not underflow the extent subtraction.
  p.addr.host = arena;
  q = (struct queue){{&p, UINT_MAX}};
  assert(initialize(&q, info) == VK_ERROR_MEMORY_MAP_FAILED && freed == 2);
  // Short region within otherwise valid BO (including pooled offset).
  b.size = 255; q = (struct queue){{&p, 64}};
  assert(initialize(&q, info) == VK_ERROR_MEMORY_MAP_FAILED && freed == 3);
  // Misaligned base and suballocation offset each rejected.
  b.size = sizeof arena; p.addr.host = arena+1; q = (struct queue){{&p, 64}};
  assert(initialize(&q, info) == VK_ERROR_MEMORY_MAP_FAILED && freed == 4);
  p.addr.host = arena; q = (struct queue){{&p, 65}};
  assert(initialize(&q, info) == VK_ERROR_MEMORY_MAP_FAILED && freed == 5);
  assert(writes == 0); sentinel(arena, sizeof arena);
  // Valid nonzero offset: clear only assigned region, preserve packed stride and flush callbacks.
  b.size = 256; q = (struct queue){{&p, 64}};
  assert(initialize(&q, info) == VK_SUCCESS && freed == 5 && writes == 3);
  struct panvk_cs_sync64 cells[3]; memcpy(cells, arena+64, sizeof cells);
  for (unsigned i=0; i<3; i++) assert(cells[i].seqno == 1 && cells[i].error == 0 && cells[i].pad == 0);
  assert(last_abs_offset == 64 + 2*sizeof(cells[0]));
  for (size_t i=64+sizeof cells; i<256; i++) assert(arena[i] == 0);
  sentinel(arena, 64); sentinel(arena+256, sizeof arena-256);
  return 0;
}
'''
with tempfile.TemporaryDirectory(prefix="rodin-jim-csf-sync-") as temp:
    root = Path(temp)
    src = root/"guard.c"
    src.write_text(preamble+cell+middle+guard+suffix)
    subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-Wstringop-overflow", "-fsanitize=undefined", "-fno-sanitize-recover=all",
                    str(src), "-o", str(root/"test")], check=True)
    subprocess.run([str(root/"test")], check=True)
print("6/6 CSF guard: NULL mapping, huge offset, short range, misaligned base, misaligned offset, valid pooled region+3 writes+canary")
