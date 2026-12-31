// SPDX-License-Identifier: GPL-2.0-or-later
// Surrounding services only. All six functions under test come from the pin.
// Test coordinates are logical stage units, NOT physical Rodin measurements.
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef int gboolean;
typedef unsigned int guint;
typedef float gfloat;
typedef struct {int x,y,width,height;} MtkRectangle;
typedef enum {META_TILE_NONE,META_TILE_MAXIMIZED,META_TILE_LEFT,META_TILE_RIGHT,
              META_TILE_TOP,META_TILE_BOTTOM} MetaTileMode;
typedef struct Window MetaWindow;
typedef struct {MetaTileMode mode; double fraction; MetaWindow *match; int monitor;} MetaWindowConfig;
typedef struct {MetaWindow *top;} MetaStack;
typedef struct {MetaWindow *owner;} MetaWindowDrag;
typedef struct {MetaWindowDrag *drag;} Compositor;
typedef struct {MetaStack *stack;Compositor *compositor;} Display;
struct Window {int minimized,monitor,workspace,rank,deco_w,deco_h; MetaWindowConfig *config;
    Display *display;MetaWindow *above,*below;MtkRectangle frame;
    struct {int min_height,min_width,height_inc,width_inc;} size_hints;};
typedef int MetaEdgeResistanceFlags;
typedef struct {int left_edges,right_edges,top_edges,bottom_edges;} MetaEdgeResistanceData;
#define TRUE 1
#define FALSE 0
#define META_EDGE_RESISTANCE_SNAP 1
#define META_EDGE_RESISTANCE_WINDOWS 2
#define META_EDGE_RESISTANCE_KEYBOARD_OP 4
#define ABS(x) abs(x)
#define MAX(x,y) ((x)>(y)?(x):(y))
#define CLAMP(x,a,b) fmax(a,fmin(x,b))
#define G_N_ELEMENTS(a) (sizeof(a)/sizeof((a)[0]))
#define MTK_RECTANGLE_INIT(x,y,w,h) ((MtkRectangle){(x),(y),(w),(h)})
#define BOX_LEFT(r) ((r).x)
#define BOX_RIGHT(r) ((r).x+(r).width)
#define BOX_TOP(r) ((r).y)
#define BOX_BOTTOM(r) ((r).y+(r).height)
#define mtk_rectangle_equal(a,b) (memcmp((a),(b),sizeof *(a))==0)
#define mtk_rectangle_overlap(a,b) ((a)->x<(b)->x+(b)->width && (b)->x<(a)->x+(a)->width && (a)->y<(b)->y+(b)->height && (b)->y<(a)->y+(a)->height)
#define g_autoptr(t) t *
#define g_return_if_fail(b) assert(b)
#define meta_window_is_tiled_top_bottom(w) ((w)->config->mode==META_TILE_TOP || (w)->config->mode==META_TILE_BOTTOM)
#define meta_window_is_tiled_side_by_side(w) ((w)->config->mode==META_TILE_LEFT || (w)->config->mode==META_TILE_RIGHT)
#define meta_window_is_tiled_half(w) (meta_window_is_tiled_side_by_side(w)||meta_window_is_tiled_top_bottom(w))
#define meta_window_config_get_tile_mode(c) ((c)->mode)
#define meta_window_config_get_tile_hfraction(c) ((c)->fraction)
#define meta_window_config_set_tile_hfraction(c,f) ((c)->fraction=(f))
#define meta_window_config_get_tile_monitor_number(c) ((c)->monitor)
#define meta_window_get_current_tile_monitor_number(w) ((w)->monitor)
#define meta_window_config_get_tile_match(c) ((c)->match)
#define meta_window_config_new_from(c) (c)
#define meta_window_get_workspace(w) ((w)->workspace)
#define meta_stack_get_top(s) ((s)->top)
#define meta_stack_get_below(s,w,b) ((w)->below)
#define meta_stack_get_above(s,w,b) ((w)->above)
#define meta_window_stack_position_compare(a,b) ((a)->rank-(b)->rank)
#define meta_window_get_frame_rect(w,r) (*(r)=(w)->frame)
#define meta_compositor_get_current_window_drag(c) ((c)->drag)
#define meta_window_drag_get_window(d) ((d)->owner)
#define meta_grab_op_is_resizing(op) (op)
#define meta_window_drag_get_grab_op(d) 1
#define meta_prefs_get_drag_threshold() 8
#define meta_window_get_work_area_for_monitor(w,m,r) (*(r)=work)
#define meta_window_get_work_area_current_monitor(w,r) (*(r)=work)
// No incidental window-edge snapping in this fake stack. The preset tiling
// branch is real; compare it with this generic path in the baseline.
#define apply_edge_snapping(old,n,...) (n)
#define apply_edge_resistance(w,old,n,...) (n)
static MtkRectangle work;
static int notified;
static void meta_window_process_config(MetaWindow *w,MetaWindowConfig *c) {
    assert(c==w->config);notified++;
}
static void meta_window_frame_rect_to_client_rect(MetaWindow *w,const MtkRectangle *a,MtkRectangle *b) {
    *b=*a;b->width-=w->deco_w;b->height-=w->deco_h;
}
#include "mutter-under-test.inc"

static void pair(int vertical,int reverse) {
    int width,height;
    MetaStack stack={0}; Compositor compositor={0};Display display={&stack,&compositor};
    MetaWindowConfig ac={vertical?META_TILE_TOP:META_TILE_LEFT,.5,NULL,0},
                     bc={vertical?META_TILE_BOTTOM:META_TILE_RIGHT,.5,NULL,0};
    MetaWindow a={.config=&ac,.display=&display,.deco_w=4,.deco_h=12,.size_hints={120,70,1,1}},
               b={.config=&bc,.display=&display,.deco_w=6,.deco_h=8,.size_hints={100,60,1,1}};
    work=vertical?(MtkRectangle){0,33,390,800}:(MtkRectangle){20,31,800,390};
    a.frame=work;b.frame=work;
    if(vertical){a.frame.height=b.frame.height=400;b.frame.y+=400;}
    else {a.frame.width=b.frame.width=400;b.frame.x+=400;}
    stack.top=reverse?&b:&a;
    MetaWindow *top=stack.top,*other=reverse?&a:&b;
    top->below=other;other->above=top;top->rank=1;other->rank=0;
    MetaWindow *match=meta_window_find_tile_match(&a,ac.mode);
    width=a.frame.width;height=a.frame.height;
    if(vertical)height=510;else width=510;
    meta_window_update_tile_fraction(&a,width,height);
    int wrap=vertical?1000:height;int wide=vertical?width:1000;
    ac.match=&b;bc.match=&a;
    adjust_size_for_tile_match(&a,&wide,&wrap);
    MtkRectangle changed=a.frame;
    if(vertical)changed.height=406;else changed.width=406;
    MetaEdgeResistanceData edges={0};
    apply_edge_resistance_to_each_side(&edges,&a,&a.frame,&changed,META_EDGE_RESISTANCE_SNAP,TRUE);
#ifdef BASELINE
    if(vertical){
        assert(!match && ac.fraction==.5 && wrap==1000 && changed.height==406);
        return; // Top/bottom partner, fraction, minima and release all failed.
    }
#endif
    assert(match==&b && meta_window_find_tile_match(&b,bc.mode)==&a);
    assert(fabs(ac.fraction-510./800.)<1e-8);
    assert((vertical?wrap:wide)==(vertical?692:734)); // partner min + its frame
    assert((vertical?changed.height:changed.width)==400); // snapped to half
    int tiny=20;
    if(vertical)adjust_size_for_tile_match(&a,&wide,&tiny);
    else adjust_size_for_tile_match(&a,&tiny,&wrap);
    assert(tiny==(vertical?132:74)); // active min + its frame
    MetaWindowDrag drag={&a};compositor.drag=&drag;notified=0;
    meta_window_update_tile_fraction(&a,width,height);assert(notified==1);
    MtkRectangle mate;
    meta_window_get_tile_area(&b,bc.mode,&mate);
    assert((vertical?mate.height:mate.width)==290 && (vertical?mate.y:mate.x)==(vertical?543:530));
    compositor.drag=NULL;
    if(vertical) b.frame.y+=40;else b.frame.x+=40;
    assert(meta_window_find_tile_match(&a,ac.mode)==NULL);
    if(vertical){b.frame.y-=40;b.frame.x+=500;assert(!meta_window_find_tile_match(&a,ac.mode));b.frame.x-=500;}
    else b.frame.x-=40;
    b.minimized=1;assert(!meta_window_find_tile_match(&a,ac.mode));b.minimized=0;
    b.workspace=1;assert(!meta_window_find_tile_match(&a,ac.mode));b.workspace=0;
    bc.monitor=1;assert(!meta_window_find_tile_match(&a,ac.mode));
}

int main(void) {
    for(int vertical=0;vertical<=1;vertical++)
        for(int reverse=0;reverse<=1;reverse++)pair(vertical,reverse);
#ifdef BASELINE
    puts("BASELINE: portrait partner rejected; height ignored; partner min and presets ignored. Landscape controls pass.");
#else
    puts("PASS native C: partner both stack orders, height/width fractions, frame minima, complement notification, release snap, mismatches.");
#endif
    return 0;
}
