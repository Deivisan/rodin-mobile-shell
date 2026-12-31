/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once

#include <glib-object.h>

/* Presence is independent of rfkill, SIM lock, connection and actual AP
 * support. Leave sensitivity and action policy to the original plugin. */
static inline gboolean
rodin_radio_bind_presence (GObject *manager, GObject *tile)
{
  if (!manager) {
    g_object_set (tile, "visible", FALSE, NULL);
    return FALSE;
  }

  g_object_bind_property (manager, "present", tile, "visible", G_BINDING_SYNC_CREATE);
  return TRUE;
}
