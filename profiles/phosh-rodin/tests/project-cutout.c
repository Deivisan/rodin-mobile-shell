/* SPDX-License-Identifier: GPL-3.0-or-later */
#include <assert.h>
#include <math.h>
#include "../data/phosh-rodin-scale.h"

static void
check (int x, int w, double scale, int a, int b)
{
  int start = (int) floor (x / scale);
  int end = start + phosh_rodin_logical_extent (x, w, scale);
  assert (start == a && end == b);
  if (w > 0) {
    assert (start * scale <= x && (start + 1) * scale > x);
    assert (end * scale >= (double) x + w && (end - 1) * scale < (double) x + w);
  }
}

int
main (void)
{
  check (571, 78, 3.125, 182, 208);
  check (0, 102, 3.125, 0, 33);
  check (571, 78, 1.0, 571, 649);
  check (1, 2, 2.0, 0, 2);
  check (2, 2, 2.0, 1, 2);
  check (1, 0, 2.0, 0, 0);
  check (-1, 2, 2.0, -1, 1);
  return 0;
}
