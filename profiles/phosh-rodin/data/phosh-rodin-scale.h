/* SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once

#include <math.h>

/* The input interval [origin, origin + extent) is in physical pixels.
 * Protect the complete interval in logical coordinates: rounding the length
 * separately misses one column if the scaled left edge is fractional.
 * Called with wl_output's negotiated positive scale, as for the origin. */
static inline int
phosh_rodin_logical_extent (int origin, int extent, double scale)
{
  if (extent <= 0)
    return 0;
  return (int) (ceil (((double) origin + extent) / scale) - floor (origin / scale));
}
