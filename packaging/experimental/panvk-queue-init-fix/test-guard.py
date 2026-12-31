#!/usr/bin/env python3
"""Compile the exact added CSF initialization block with a fake BO; no GPU."""
import os
from pathlib import Path
import subprocess
import tempfile

patch = Path(__file__).with_name("guard-csf-event-map.patch").read_text()
postimage = "\n".join(s[1:] for s in patch.splitlines()
                      if s.startswith(" ") or (s.startswith("+") and not s.startswith("+++")))
added = postimage[postimage.index("   /* A non-NULL BO"):postimage.index("   result = panvk_priv_bo_create")]
# The fixture compiles the same added statements as the patch, not a reimplementation.
assert "VK_ERROR_MEMORY_MAP_FAILED" in added
prefix = r'''
#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <stdalign.h>
#include <string.h>
enum { VK_ERROR_MEMORY_MAP_FAILED = -5, VK_SUCCESS = 0, PANVK_SUBQUEUE_COUNT = 3 };
struct panvk_cs_sync64 { uint64_t seqno; uint32_t error; uint32_t pad; };
struct bo { size_t size; };
struct panvk_priv_bo { struct bo *bo; struct { void *host; } addr; };
struct queue { unsigned syncobjs; };
static unsigned writes;
static size_t offsets[3], widths[3];
static size_t pan_kmod_bo_size(struct bo *bo) { return bo->size; }
static void *panvk_priv_mem_write_end(unsigned mem, size_t off, size_t bytes)
{
    assert(mem == 123 && writes < PANVK_SUBQUEUE_COUNT);
    offsets[writes] = off; widths[writes++] = bytes;
    return NULL;
}
static int initialize(struct queue *queue, struct panvk_priv_bo *sync_bo) {
'''
suffix = r'''
    return VK_SUCCESS;
}
int main(void) {
    struct queue q = { 123 };
    struct panvk_cs_sync64 cells[4];
    memset(cells, 0xab, sizeof cells);
    struct bo b = { 3 * sizeof(cells[0]) };
    struct panvk_priv_bo p = { &b, {NULL} };
    assert(initialize(&q, &p) == VK_ERROR_MEMORY_MAP_FAILED && writes == 0);
    p.addr.host = cells; p.bo = NULL;
    assert(initialize(&q, &p) == VK_ERROR_MEMORY_MAP_FAILED && writes == 0);
    p.bo = &b; b.size--;
    assert(initialize(&q, &p) == VK_ERROR_MEMORY_MAP_FAILED && writes == 0);
    b.size++; p.addr.host = (char *)cells + 1;
    assert(initialize(&q, &p) == VK_ERROR_MEMORY_MAP_FAILED && writes == 0);
    for (size_t i=0;i<sizeof cells;i++) assert(((unsigned char *)cells)[i] == 0xab);
    p.addr.host = cells;
    assert(initialize(&q, &p) == VK_SUCCESS && writes == 3);
    for (size_t i=0;i<3;i++) {
        assert(cells[i].seqno == 1 && cells[i].error == 0 && cells[i].pad == 0);
        assert(offsets[i] == i*sizeof(cells[0]) && widths[i] == sizeof(cells[0]));
    }
    for (size_t i=0;i<sizeof cells[3];i++) assert(((unsigned char *)&cells[3])[i] == 0xab);
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix="rodin-csf-map-") as tmp:
    path = Path(tmp)
    c = path / "guard.c"
    c.write_text(prefix + added + suffix)
    # Detect pointer/array UB in addition to the compiler diagnostic being addressed.
    subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-O2", "-Wall", "-Wextra",
                    "-Werror", "-Wstringop-overflow", "-fsanitize=undefined",
                    "-fno-sanitize-recover=all", str(c), "-o", str(path/"guard")], check=True)
    subprocess.run([str(path/"guard")], check=True)
print("5/5: NULL host, NULL BO, short allocation, misalignment, valid cells+canary (UBSan)")
