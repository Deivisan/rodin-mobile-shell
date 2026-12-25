#!/usr/bin/env bash
# Resolve a ref e o commit de cada stack usando apenas "git ls-remote"
# (sem API, sem autenticação e sem rate limit).
#
# Uso:
#   resolve-upstream-refs.sh --all                      tabela pinned x latest
#   resolve-upstream-refs.sh <componente> <pinned|latest> [custom_ref]
# Saída (um componente): url=, ref=, sha=
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=versions.env
. "$HERE/versions.env"

COMPONENTS=(umbriel noctalia noctalia-greeter luciole phosh phoc stevia plasma-mobile mutter-mobile gnome-shell-mobile)

url_of() {
    case "$1" in
        umbriel|noctalia|noctalia-greeter|luciole) echo "https://github.com/noctalia-dev/$1.git" ;;
        phosh|phoc|stevia) echo "https://gitlab.gnome.org/World/Phosh/$1.git" ;;
        plasma-mobile) echo "https://github.com/KDE/plasma-mobile.git" ;;   # espelho oficial: invent.kde.org responde 403 aos runners
        mutter-mobile|gnome-shell-mobile) echo "https://gitlab.gnome.org/World/MobileShell/$1.git" ;;
        *) echo "componente desconhecido: $1" >&2; return 1 ;;
    esac
}

pinned_of() {
    local var
    var="$(echo "$1" | tr 'a-z-' 'A-Z_')_PINNED"
    echo "${!var}"
}

# Última tag estável X.Y[.Z]. Ignora rc/alpha/beta e as pré-releases do KDE (patch >= 80).
latest_tag() {
    git ls-remote --tags --refs "$1" \
        | awk '{sub("refs/tags/","",$2); print $2}' \
        | grep -E '^v?[0-9]+\.[0-9]+(\.[0-9]+)?$' \
        | grep -Ev '\.[89][0-9]$' \
        | sort -V | tail -n1
}

# GNOME Mobile: maior branch mobile-NN.
latest_mobile_branch() {
    git ls-remote --heads "$1" \
        | awk '{sub("refs/heads/","",$2); print $2}' \
        | grep -E '^mobile-[0-9]+$' | sort -V | tail -n1
}

# SHA do commit de uma ref (tag anotada é desreferenciada). Se a ref já for um SHA, devolve a própria.
sha_of() {
    local url="$1" ref="$2" out
    out="$(git ls-remote "$url" | awk -v r="$ref" '
        $2=="refs/tags/" r "^{}" {peeled=$1}
        $2=="refs/tags/" r || $2=="refs/heads/" r {plain=$1}
        END {if (peeled) print peeled; else print plain}')"
    echo "${out:-$ref}"
}

resolve() {
    local comp="$1" mode="$2" custom="${3:-}" url ref
    url="$(url_of "$comp")"
    if [ -n "$custom" ]; then
        ref="$custom"
    elif [ "$mode" = latest ]; then
        case "$comp" in
            mutter-mobile|gnome-shell-mobile) ref="$(latest_mobile_branch "$url")" ;;
            *) ref="$(latest_tag "$url")" ;;
        esac
    else
        ref="$(pinned_of "$comp")"
    fi
    [ -n "$ref" ] || { echo "não foi possível resolver $comp ($mode)" >&2; return 1; }
    echo "url=$url"
    echo "ref=$ref"
    echo "sha=$(sha_of "$url" "$ref")"
}

if [ "${1:---all}" = --all ]; then
    printf '| %s | %s | %s | %s |\n' componente pinned latest "commit (latest)"
    printf '|---|---|---|---|\n'
    for c in "${COMPONENTS[@]}"; do
        info="$(resolve "$c" latest)"
        ref="$(sed -n 's/^ref=//p' <<<"$info")"
        sha="$(sed -n 's/^sha=//p' <<<"$info")"
        printf '| %s | %s | %s | %s |\n' "$c" "$(pinned_of "$c")" "$ref" "${sha:0:10}"
    done
else
    resolve "$@"
fi
