#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# Minimal Rodin lab session, without modem, backlight or suspend policy.
set -eu
. sxmo_common.sh
[ "${SXMO_DEVICE_NAME:-}" = 'xiaomi,rodin' ] && [ "${SXMO_WM:-}" = sway ] || exit 1
for cmd in superd superctl lisgd wvkbd-mobintl sxmo_jobs.sh timeout; do
    command -v "$cmd" >/dev/null || { echo "Sxmo-Rodin: missing $cmd" >&2; exit 1; }
done
sxmo_jobs.sh start daemon_manager superd
ready=0
for attempt in 1 2 3 4 5 6; do
    if timeout -k 1 1 superctl status >/dev/null 2>&1; then ready=1; break; fi
    sleep .25
done
if [ "$ready" = 0 ]; then
    echo 'Sxmo-Rodin: supervisor timeout; gestures not started' >&2
    sxmo_jobs.sh stop daemon_manager
    exit 1
fi
# This lab owns an isolated XDG state only. Never replace an existing lock/symlink.
state=${SXMO_STATE:?}
if [ -L "$state" ] || { [ -e "$state" ] && { [ ! -f "$state" ] || [ "$(cat "$state")" != unlock ]; }; }; then
    echo 'Sxmo-Rodin: state is not an unlocked bench; leaving it untouched' >&2
    sxmo_jobs.sh stop daemon_manager
    exit 1
fi
if [ ! -e "$state" ]; then
    (set -C; umask 077; printf '%s' unlock >"$state") || { sxmo_jobs.sh stop daemon_manager; exit 1; }
fi
timeout -k 1 3 superctl start sxmo_hook_lisgd
sxmo_jobs.sh start statusbar_periodics sxmo_run_aligned.sh 60 sxmo_hook_statusbar.sh periodics
