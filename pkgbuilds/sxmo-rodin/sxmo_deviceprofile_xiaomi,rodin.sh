#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# Called by _sxmo_load_environments from sxmo-utils, selected by the real DT.
export SXMO_SWAY_SCALE=3
export SXMO_WOFI_SMALLSCREEN=1
export SXMO_DISABLE_KEYBINDS=1
export SXMO_STATES=unlock
# Empty is NOT disabled (upstream uses :-screenoff 3); keep an unreachable state.
export SXMO_SUSPENDABLE_STATES='rodin_no_suspend 0'
export SXMO_KEYBOARD=rodin-sxmo-osk
