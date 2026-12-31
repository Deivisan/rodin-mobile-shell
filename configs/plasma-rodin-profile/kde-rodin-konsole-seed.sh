#!/usr/bin/env bash
# Only the disposable KDE-Rodin session; no packages, real HOME, system toolbar or shell aliases.
set -eu
[[ ${HOME:-} == /home/lab && ${XDG_RUNTIME_DIR:-} == /lab-runtime && -e /lab-profile-config/kde-rodin.enabled ]]
data=$HOME/.local/share
cfg=$HOME/.config
[[ -d $cfg && ! -L $cfg ]]
if [[ -e $cfg/konsolerc || -e $data/konsole/Konsole-Rodin.profile ]]; then
    # Never override an explicit profile choice. Safe on subsequent runs.
    exit 0
fi
install -Dm600 /lab-profile-config/Konsole-Rodin.profile "$data/konsole/Konsole-Rodin.profile"
printf '[Desktop Entry]\nDefaultProfile=Konsole-Rodin.profile\n\n[KonsoleWindow]\nRememberWindowSize=false\n\n[TabBar]\nTabBarVisibility=ShowTabBarWhenNeeded\n' > "$cfg/konsolerc"
if [[ -d /lab-profile-config/konsole-rodin-chrome ]]; then
    for f in konsoleui.rc sessionui.rc; do
        out=$data/kxmlgui5/konsole/$f
        [[ -e $out ]] || install -Dm600 "/lab-profile-config/konsole-rodin-chrome/$f" "$out"
    done
fi
