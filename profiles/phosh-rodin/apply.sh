#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
source "$here/upstream.env"
for stack in phosh stevia; do
  tree="$1/$stack"; var="${stack^^}_COMMIT"
  [[ $(git -C "$tree" rev-parse HEAD) == "${!var}" ]] || { echo "Fonte $stack divergente" >&2; exit 1; }
  git -C "$tree" apply --check "$here/patches/$stack-0.59.patch"
done
for stack in phosh stevia; do git -C "$1/$stack" apply "$here/patches/$stack-0.59.patch"; done
git -C "$1/phosh" apply --check "$here/patches/phosh-rodin-dt.patch"
git -C "$1/phosh" apply "$here/patches/phosh-rodin-dt.patch"
git -C "$1/phosh" apply --check "$here/patches/phosh-rodin-topbar.patch"
git -C "$1/phosh" apply "$here/patches/phosh-rodin-topbar.patch"
install -m644 "$here/data/phosh-rodin-scale.h" "$1/phosh/src/"
install -m644 "$here/data/rodin-radio-presence.h" "$1/phosh/src/"
install -m644 "$here/data/rodin-panel-fallback.h" "$1/phosh/src/"
install -m644 "$here/data/rodin-topbar.h" "$1/phosh/src/"
install -m644 "$here/data/xiaomi,rodin.json" "$1/phosh/src/"
install -m644 "$here/data/br.json" "$1/stevia/src/layouts/"
python3 "$here/make-terminal.py" "$1/stevia/src/layouts/terminal.json" "$1/stevia/src/rodin-terminal-br.json"
