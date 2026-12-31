#!/usr/bin/env python3
"""Compile the 887/1150 CI failure's exact fixed expression, not Mesa or the GPU."""
from pathlib import Path
import subprocess
import tempfile
patch = Path(__file__).with_name('review-jm-v6-bool.patch').read_text()
post = '\n'.join(s[1:] for s in patch.splitlines()
                 if s.startswith(' ') or (s.startswith('+') and not s.startswith('+++')))
expr = post[post.index('      const bool writes_pos ='):post.index(';', post.index('      const bool writes_pos ='))+1]
pre = r'''
#include <stdbool.h>
#include <stddef.h>
#include <assert.h>
enum { VARYING_SLOT_POS = 0 };
struct slot {}; struct formats { bool has_pos; };
struct shader { struct {int max_output_prims;} gs; struct {struct {struct formats formats;} varyings;} info; };
struct cmd { struct { struct {struct {struct shader *shader;} gs;} gfx; } state; };
static const struct shader *panvk_shader_only_variant(const struct shader *s) {return s;}
static const struct slot *pan_varying_layout_find_slot(const struct formats *f, int location) {
  static const struct slot p;
  assert(location == VARYING_SLOT_POS);
  return f->has_pos ? &p : NULL;
}
static bool writes(struct cmd *cmdbuf, struct shader *vs) {
'''
post = r'''
return writes_pos;
}
int main(void) {
 struct shader vs = {0}, gs = {0}; struct cmd cmd = {0};
 assert(!writes(&cmd,&vs)); vs.info.varyings.formats.has_pos=true;
 assert(writes(&cmd,&vs)); cmd.state.gfx.gs.shader=&gs;
 assert(!writes(&cmd,&vs)); gs.gs.max_output_prims=1;
 assert(writes(&cmd,&vs)); vs.info.varyings.formats.has_pos=false;
 assert(writes(&cmd,&vs));
}
'''
with tempfile.TemporaryDirectory(prefix='rodin-jm-bool-') as tmp:
    p=Path(tmp); (p/'test.c').write_text(pre+expr+post)
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror=int-conversion','-Werror',
                    str(p/'test.c'),'-o',str(p/'test')],check=True)
    subprocess.run([str(p/'test')],check=True)
print('5/5 bool branch conditions; exact expression, -Werror=int-conversion')
