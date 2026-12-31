#!/usr/bin/env bash
# Build host, pinned ARM64 userspace, no contact with Rodin, no visuals. Verifies the actual seed CLI through Qt/KConfig.
set -euo pipefail
target=$(realpath "${1:?target ARM64 rootfs}")
bundle=$(realpath "${2:?bundle}")
repo=$(realpath "$(dirname "$0")/..")
"$bundle/tools/plasma-rodin-profile-session.sh" --verify
[[ -e $target/usr/bin/kreadconfig6 && -e $target/usr/bin/locale && -d $bundle/locales/pt_BR.utf8 ]]
stage=$(mktemp -d); trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/apps" "$stage/config"
for spec in 'firefox WebBrowser' 'org.telegram.desktop Network' 'ai.opencode.desktop.dev Development' 'vlc AudioVideo' 'org.kde.mobile.plasmasettings Settings' 'vim Utility' 'org.kde.keditbookmarks Utility'; do
    read -r id catg <<< "$spec"
    printf '[Desktop Entry]\nType=Application\nName=%s\nExec=/usr/bin/true\nCategories=%s;\n' "$id" "$catg" > "$stage/apps/$id.desktop"
    case "$id" in
        firefox) printf 'MimeType=text/html;x-scheme-handler/http;x-scheme-handler/https;\n' >> "$stage/apps/$id.desktop" ;;
        vlc) printf 'MimeType=video/mp4;audio/mpeg;\n' >> "$stage/apps/$id.desktop" ;;
    esac
done
cp "$bundle/config/kde-rodin.enabled" "$stage/config/"
# Build an isolated filesystem: only /tmp, /lab-runtime, and this /home/lab are writable.
bwrap --unshare-all --die-with-parent --tmpfs / --ro-bind "$target/usr" /usr --symlink usr/lib /lib --symlink usr/bin /bin \
    --dev /dev --proc /proc --tmpfs /tmp --dir /home --dir /home/lab --dir /lab-runtime \
    --ro-bind "$stage/apps" /usr/share/applications --ro-bind "$stage/config" /lab-profile-config \
    --ro-bind "$bundle/locales" /lab-runtime/locales --ro-bind "$bundle/tools/kde-rodin-seed.py" /lab-seed.py \
    --clearenv --setenv HOME /home/lab --setenv XDG_RUNTIME_DIR /lab-runtime --setenv XDG_CONFIG_HOME /home/lab/.config \
    --setenv LANG pt_BR.UTF-8 --setenv LC_ALL pt_BR.UTF-8 --setenv LOCPATH /lab-runtime/locales --setenv PATH /usr/bin \
    -- /usr/bin/bash -euc '
        [[ $(locale charmap) == UTF-8 && $(locale decimal_point) == , ]]
        ! python3 /lab-seed.py --ephemeral-home /tmp --applications /usr/share/applications >/dev/null 2>&1
        python3 /lab-seed.py --ephemeral-home /home/lab --applications /usr/share/applications >/tmp/roles.json
        python3 -c "import json; d=json.load(open(\"/tmp/roles.json\")); assert d[\"masked\"]==2 and d[\"package_removals\"]==0 and all(len(v)==1 for v in d[\"visible\"].values())"
        rule=b0ea4614-4317-4a05-b315-f3c4fe0c6c0b
        getrule(){ kreadconfig6 --file kwinrulesrc --group "$rule" --key "$1"; }
        [[ $(getrule wmclass) == org.kde.mobile.plasmasettings && $(getrule types) == 1 ]]
        [[ $(getrule maximizevertrule) == 3 && $(getrule maximizehorizrule) == 3 ]]
        [[ $(getrule decorationpolicy) == none && $(getrule decorationpolicyrule) == 3 ]]
        [[ -z $(getrule fullscreenrule) ]]
        for p in AC Battery LowBattery; do
            [[ $(kreadconfig6 --file powerdevilrc --group "$p" --group SuspendAndShutdown --key AutoSuspendAction) == 0 ]]
            [[ $(kreadconfig6 --file powerdevilrc --group "$p" --group Display --key DimDisplayIdleTimeoutSec) == 120 ]]
            [[ $(kreadconfig6 --file powerdevilrc --group "$p" --group Display --key TurnOffDisplayIdleTimeoutSec) == 300 ]]
        done
        [[ $(kreadconfig6 --file kxkbrc --group Layout --key Model) == abnt2 ]]
        [[ $(kreadconfig6 --file kxkbrc --group Layout --key LayoutList) == br ]]
        [[ $(kreadconfig6 --file plasmakeyboardrc --group General --key enabledLocales) == pt_BR ]]
        grep -q "^video/mp4=vlc.desktop;" "$HOME/.config/mimeapps.list"
        grep -q "^x-scheme-handler/https=firefox.desktop;" "$HOME/.config/mimeapps.list"
        grep -q "^NoDisplay=true" "$HOME/.local/share/applications/vim.desktop"
        grep -q "^Exec=/usr/bin/true" "$HOME/.local/share/applications/vim.desktop"
        [[ ! -e "$HOME/.local/share/applications/org.telegram.desktop.desktop" ]]
    '
echo 'PASS native-format ARM64 locale + Qt KConfig 3 energy profiles + physical/OSK identifiers + MIME + visible app classes + scope-deny (build host, no UI or suspend)'
