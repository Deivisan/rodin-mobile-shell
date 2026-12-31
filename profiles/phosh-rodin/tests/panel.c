/* Exercises the same libgmobile API Phosh 0.59 uses; not a DSI screenshot. */
#include <gmobile.h>
#include <gio/gio.h>
int main(int n, char **argv) {
  g_assert_cmpint(n, ==, 2);
  gm_init();
  g_autoptr(GError) err=NULL;
  g_autoptr(GResource) resource=g_resource_load(argv[1], &err);
  g_assert_no_error(err);
  g_resources_register(resource);
  const char *known[]={"xiaomi,rodin",NULL}, *unknown[]={"other,test-fixture",NULL};
  g_autoptr(GmDeviceInfo) board=gm_device_info_new(known), foreign=gm_device_info_new(unknown);
  GmDisplayPanel *panel=gm_device_info_get_display_panel(board);
  g_assert_nonnull(panel); g_assert_null(gm_device_info_get_display_panel(foreign));
  g_assert_cmpint(gm_display_panel_get_x_res(panel),==,1220);
  g_assert_cmpint(gm_display_panel_get_y_res(panel),==,2712);
  GListModel *cut=gm_display_panel_get_cutouts(panel);
  g_assert_cmpuint(g_list_model_get_n_items(cut),==,1);
  g_autoptr(GmCutout) hole=g_list_model_get_item(cut,0);
  const GmRect *r=gm_cutout_get_bounds(hole);
  g_assert_cmpint(r->x,==,571); g_assert_cmpint(r->y,==,0);
  g_assert_cmpint(r->width,==,78); g_assert_cmpint(r->height,==,102);
  g_resources_unregister(resource);
  return 0;
}
