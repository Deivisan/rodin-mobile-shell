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
install -m644 "$here/data/rodin-radio-presence.h" "$1/phosh/src/"
install -m644 "$here/data/xiaomi,rodin.json" "$1/phosh/src/"
install -m644 "$here/data/br.json" "$1/stevia/src/layouts/"
