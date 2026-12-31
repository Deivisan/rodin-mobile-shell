// SPDX-License-Identifier: MIT
// Native test of real listener guards; it never tries to create a socket.
#define main marker_entry
#include "marker.c"
#undef main
#include <assert.h>
int main(void) {
    int x,y; struct wl_output *physical=(void*)&x, *other=(void*)&y;
    want=&outs[0];want->p=physical;
    enter(NULL,NULL,physical);assert(entered&&!wrong);
    leave(NULL,NULL,physical);assert(!entered&&!wrong);
    enter(NULL,NULL,other);assert(wrong&&!entered);
    uint32_t flags[]={XDG_TOPLEVEL_STATE_ACTIVATED,XDG_TOPLEVEL_STATE_FULLSCREEN};
    struct wl_array states={.size=sizeof(flags),.data=flags};
    topcfg(NULL,NULL,407,904,&states);assert(pending_full&&pending_w==407&&pending_h==904);
    states.size=sizeof(*flags);topcfg(NULL,NULL,400,800,&states);assert(!pending_full);
    assert(valid_size(1220,2712)&&valid_size(2712,1220)&&!valid_size(2712,2712));
    assert(!valid_size(-1,10)&&!valid_size(10,0));
    struct buf example={.busy=true};release(&example,NULL);assert(!example.busy);
    return 0;
}
