/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once

#include <glib.h>
#include <gmobile.h>

/* Resource selection is independent of DT compatible; caller must check
 * canonical native identity, DSI output and current mode. No DT alias. */
#define RODIN_PANEL_RESOURCE "/mobi/phosh/gmobile/devices/display-panels/xiaomi,rodin.json"

static inline gboolean
rodin_panel_attested (const char *stdout_text, int child_wait_status)
{
  return g_spawn_check_wait_status (child_wait_status, NULL) &&
    g_strcmp0 (stdout_text, "rodin-native-panel-v1\n") == 0;
}

static inline gboolean
rodin_panel_monitor_matches (gboolean is_primary, gboolean is_dsi, const char *name,
                             int width, int height)
{
  return is_primary && is_dsi && g_strcmp0 (name, "DSI-1") == 0 &&
    width == 1220 && height == 2712;
}

static inline gboolean
rodin_soc_candidate (const char * const *compatibles)
{
  if (!compatibles)
    return FALSE;
  for (guint i = 0; compatibles[i]; i++) {
    if (g_ascii_strcasecmp (compatibles[i], "mediatek,mt6899") == 0)
      return TRUE; /* Only selects whether to run the native identity probe. */
  }
  return FALSE;
}

static inline GmDisplayPanel *
rodin_load_fallback_panel (void)
{
  const char *argv[] = {
    "/usr/bin/timeout", "--foreground", "-k", "0.2s", "1.5s", "/usr/bin/python3",
    "-I", "-B", "/usr/lib/phosh-rodin/panel-probe.py", NULL
  };
  g_autofree char *output = NULL;
  int status = 0;
  if (!g_spawn_sync (NULL, (char **) argv, NULL,
                     G_SPAWN_STDERR_TO_DEV_NULL, NULL, NULL,
                     &output, NULL, &status, NULL) ||
      !rodin_panel_attested (output, status))
    return NULL;
  return gm_display_panel_new_from_resource (RODIN_PANEL_RESOURCE, NULL);
}
