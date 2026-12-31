#!/usr/bin/python3
# Exercise callback text from the patched VLC3 translation unit, with a minimal
# fake Wayland buffer. Does not load VLC/Qt/Wayland or run a graphical surface.
import pathlib, subprocess, tempfile, sys
text=pathlib.Path(sys.argv[1]).read_text()
a=text.index("static void buffer_release_cb")
b=text.index("static const struct wl_buffer_listener",a)
callback=text[a:b]
a=text.index("static void PictureDetach")
b=text.index("static picture_pool_t *Pool",a)
detach=text[a:b]
pre=r'''
#include <stdlib.h>
#include <stdio.h>
struct wl_buffer { void *userdata; unsigned destroyed; };
typedef struct { int refs; struct wl_buffer *p_sys; } picture_t;
static unsigned releases;
static void *wl_buffer_get_user_data(struct wl_buffer *b) { return b->userdata; }
static void wl_buffer_set_user_data(struct wl_buffer *b,void *x) { b->userdata=x; }
static void picture_Release(picture_t *p) { if (p->refs!=1) abort(); p->refs--; releases++; }
static void wl_buffer_destroy(struct wl_buffer *b) { if (b->destroyed++) abort(); }
#define CHECK(c) do { if(!(c)) abort(); } while(0)
'''
main=r'''
int main(void) {
 struct wl_buffer b={0}, pending={0}, never={0};
 picture_t p={1,&b}, q={1,&pending}, unused={1,&never}, wrong={1,0};
 b.userdata=&p;
 buffer_release_cb(&wrong,&b); CHECK(releases==0 && b.userdata==&p);
 buffer_release_cb(&p,&b); CHECK(releases==1 && p.refs==0 && !b.userdata);
 buffer_release_cb(&p,&b); buffer_release_cb(NULL,&b); CHECK(releases==1);
 PictureDetach(NULL,&p); CHECK(releases==1 && b.destroyed==1);
 pending.userdata=&q;
 PictureDetach(NULL,&q); CHECK(releases==2 && q.refs==0 && !pending.userdata && pending.destroyed==1);
 PictureDetach(NULL,&unused); CHECK(releases==2 && unused.refs==1 && never.destroyed==1);
 puts("PASS: mismatch, released once, stale event, detach after release, missing release, unused");
 return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d); src=p/"t.c"; src.write_text(pre+callback+detach+main)
 for flag in ("-UNDEBUG","-DNDEBUG"):
  subprocess.run(["cc","-Wall","-Wextra","-Werror",flag,str(src),"-o",str(p/"test")],check=True)
  subprocess.run([str(p/"test")],check=True)
