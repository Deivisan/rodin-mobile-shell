/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once
#include <math.h>
#include <stdbool.h>

/* Keep the compositor's normal geometry outside the identified portrait DSI.
 * 102 is the conservative Android cutout envelope bottom, not lens diameter.
 * One extra logical pixel avoids a fractional/raster boundary touching content. */
static inline unsigned int
rodin_safe_bar_height (bool eligible, double scale, unsigned int normal)
{
  if (!eligible || !isfinite (scale) || scale < 1.0 || scale > 5.0)
    return normal;
  unsigned int safe = (unsigned int) ceil (102.0 / scale) + 1u;
  return safe > normal ? safe : normal;
}


static inline int
rodin_folded_margin (int surface_height, unsigned int bar_height)
{
  int margin = (int) bar_height - surface_height;
  return margin < 0 ? margin : 0;
}

static inline int
rodin_drag_offset (int surface_height, unsigned int bar_height, int settings_offset)
{
  return surface_height - (int) bar_height - settings_offset;
}
