#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# Upstream independently picks the FIRST wl_output when -w/-h are missing.
# Restarted by Sxmo on rotate: the call must re-read the *internal* output.
set -eu
[ -n "${SXMO_LISGD_INPUT_DEVICE:-}" ] || exit 1
fields=$(rodin-sxmo-panel) || exit 1
set -- $fields
[ "$#" = 2 ] || exit 1
exec /usr/lib/sxmo-utils-rodin/lisgd-default.sh -w 1220 -h 2712 -o "$2"
