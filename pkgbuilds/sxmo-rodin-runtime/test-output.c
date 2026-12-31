// SPDX-License-Identifier: MIT
// Synthetic wl_output names/pointers only. No Wayland server required.
#include "rodin-output.h"
int main(int argc, char **argv) {
    static char a,b;
    static struct rodin_out panel = {.out=(struct wl_output *)&a};
    static struct rodin_out external = {.out=(struct wl_output *)&b};
    panel.next=&external; rodin_outputs=&panel;
    if (argc!=2) return 2;
    if (!strcmp(argv[1],"default")) return rodin_target()!=NULL;
    rodin_wanted_name="DSI-1";
    rodin_name(&external,external.out,"HEADLESS-1");
    rodin_name(&panel,panel.out,strcmp(argv[1],"missing") ? "DSI-1":"HDMI-A-1");
    if (!strcmp(argv[1],"duplicate")) rodin_name(&external,external.out,"DSI-1");
    // unrelated hotplug removal does not select/deselect the panel.
    rodin_remove(41);
    return rodin_target()!=panel.out;
}
