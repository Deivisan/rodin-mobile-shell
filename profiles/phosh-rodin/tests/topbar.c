#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "rodin-topbar.h"
int main(void)
{
  const double scale[]={2.5,2.75,3.0,3.125,3.25,4.0};
  const unsigned int expected[]={42,39,35,34,33,32};
  for (unsigned int i=0;i<sizeof(scale)/sizeof(scale[0]);++i) {
    unsigned h=rodin_safe_bar_height(true,scale[i],32);
    assert(h==expected[i] && h*scale[i]>102.0);
    int surface=(int) (2712.0 /scale[i]);
    assert(rodin_folded_margin(surface,h)==-rodin_drag_offset(surface,h,0));
    assert(rodin_drag_offset(surface,h,5)==surface-(int)h-5);
    assert(rodin_folded_margin(10,h)==0);
    assert(rodin_safe_bar_height(false,scale[i],32)==32);
    printf("%.3g× -> %u logical; safe physical %g, drag/zone consistent\n",
           scale[i],h,h*scale[i]);
  }
  assert(rodin_safe_bar_height(true,NAN,32)==32);
  assert(rodin_safe_bar_height(true,INFINITY,32)==32);
  assert(rodin_safe_bar_height(true,0,32)==32);
  /* Primary DSI to HDMI/default and back, same scale but no inherited reservation. */
  assert(rodin_safe_bar_height(true,3.125,32)==34);
  assert(rodin_safe_bar_height(false,3.125,32)==32);
  assert(rodin_safe_bar_height(true,3.125,32)==34);
}
