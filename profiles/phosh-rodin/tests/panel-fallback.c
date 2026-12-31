/* Real gmobile resource API, subprocess outcome and monitor mode predicates.
 * No hardware, only synthetic arguments to the gate. */
#include <gio/gio.h>
#include <gmobile.h>
#include "rodin-panel-fallback.h"

int main (int argc, char **argv)
{
  gm_init ();
  g_assert_cmpint (argc, ==, 2);
  g_autoptr(GError) e = NULL;
  g_autoptr(GResource) r = g_resource_load (argv[1], &e);
  g_assert_no_error (e); g_resources_register (r);
  const char *soc[] = {"mediatek,MT6899", NULL};
  const char *other[] = {"mediatek,MT6889", NULL};
  const char *dt[] = {"xiaomi,rodin", "mediatek,mt6899", NULL};
  g_autoptr(GmDeviceInfo) a = gm_device_info_new (soc), b = gm_device_info_new (dt);
  g_assert_null (gm_device_info_get_display_panel (a));
  g_assert_nonnull (gm_device_info_get_display_panel (b));
  g_assert_true (rodin_soc_candidate (soc)); g_assert_false (rodin_soc_candidate (other));
  g_assert_false (rodin_soc_candidate (NULL));
  g_assert_true (rodin_panel_attested ("rodin-native-panel-v1\n", 0));
  g_assert_false (rodin_panel_attested ("rodin-native-panel-v1\n", 3 << 8));
  g_assert_false (rodin_panel_attested ("rodin-native-panel-v1\nextra", 0));
  g_assert_false (rodin_panel_attested (NULL, 0));
  g_assert_true (rodin_panel_monitor_matches (TRUE, TRUE, "DSI-1", 1220, 2712));
  g_assert_false (rodin_panel_monitor_matches (TRUE, FALSE, "DSI-1", 1220, 2712));
  g_assert_false (rodin_panel_monitor_matches (FALSE, TRUE, "DSI-1", 1220, 2712));
  g_assert_false (rodin_panel_monitor_matches (TRUE, TRUE, "Virtual-1", 1220, 2712));
  g_assert_false (rodin_panel_monitor_matches (TRUE, TRUE, "DSI-1", 1080, 2400));
  /* Native panel stays connected while primary changes DSI→HDMI→none→DSI.
   * The production update_layout uses this same gate and drops offsets when false. */
  gboolean eligible[] = {
    rodin_panel_monitor_matches (TRUE, TRUE, "DSI-1", 1220,2712),
    rodin_panel_monitor_matches (FALSE, TRUE, "DSI-1",1220,2712),
    rodin_panel_monitor_matches (FALSE,FALSE,NULL,0,0),
    rodin_panel_monitor_matches (TRUE,TRUE,"DSI-1",1220,2712),
  };
  g_assert_true (eligible[0]); g_assert_false (eligible[1]);
  g_assert_false (eligible[2]); g_assert_true (eligible[3]);
  g_autoptr(GmDisplayPanel) p = gm_display_panel_new_from_resource (RODIN_PANEL_RESOURCE, &e);
  g_assert_no_error (e); g_assert_cmpint (gm_display_panel_get_x_res (p), ==, 1220);
  g_assert_cmpint (gm_display_panel_get_y_res (p), ==, 2712);
  g_resources_unregister (r);
  g_print ("libgmobile native API: generic NULL, explicit panel 1220x2712; token/monitor negatives passed\n");
}
