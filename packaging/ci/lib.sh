#!/usr/bin/env bash
# Funções comuns aos builds. Roda dentro do container Arch Linux ARM (aarch64).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="$ROOT/work"
DIST="$ROOT/dist"
STAGE="$WORK/stage"
export CCACHE_DIR="$ROOT/.ccache"
export CCACHE_MAXSIZE="${CCACHE_MAXSIZE:-600M}"
MODE="${MODE:-pinned}"
[ -n "$MODE" ] || MODE=pinned
CUSTOM_REF="${CUSTOM_REF:-}"
mkdir -p "$WORK" "$DIST" "$STAGE"
: > "$DIST/BUILDINFO"

note() { echo "$*" | tee -a "$DIST/BUILDINFO"; }
group() { echo "::group::$*"; }
endgroup() { echo "::endgroup::"; }

# install_deps "pkg_a pkg_b" extra...
#   Instala as dependências de runtime que o repositório do Arch Linux ARM declara
#   para os pacotes do 1º argumento (excluindo eles próprios) mais os extras.
install_deps() {
    local targets="$1"; shift
    local -a deps=()
    local pkg dep name
    for pkg in $targets; do
        for dep in $(LC_ALL=C pacman -Si "$pkg" | sed -n 's/^Depends On *: //p'); do
            [ "$dep" = None ] && continue
            name="${dep%%[<>=]*}"
            case " $targets " in *" $name "*) continue ;; esac
            case "$name" in libmutter-*) continue ;; esac
            case "$dep" in *.so=*) deps+=("$dep") ;; *) deps+=("$name") ;; esac
        done
    done
    group "pacman: dependências"
    pacman -S --noconfirm --needed "${deps[@]}" "$@"
    endgroup
}

# fetch <componente> — resolve a ref (MODE/CUSTOM_REF) e baixa o código em work/<componente>.
# CUSTOM_REF só vale para o componente principal, indicado em PRIMARY.
fetch() {
    local comp="$1" custom="" info url ref sha
    [ "$comp" = "${PRIMARY:-}" ] && custom="$CUSTOM_REF"
    info="$("$ROOT/packaging/resolve-upstream-refs.sh" "$comp" "$MODE" "$custom")"
    url="$(sed -n 's/^url=//p' <<<"$info")"
    ref="$(sed -n 's/^ref=//p' <<<"$info")"
    sha="$(sed -n 's/^sha=//p' <<<"$info")"
    group "fetch $comp $ref ($sha)"
    rm -rf "$WORK/$comp"
    git init -q "$WORK/$comp"
    git -C "$WORK/$comp" remote add origin "$url"
    # SHAs abreviados não podem ser pedidos ao servidor: nesse caso baixa o histórico.
    if [[ "$sha" =~ ^[0-9a-f]{7,39}$ ]]; then
        git -C "$WORK/$comp" fetch -q --filter=blob:none origin '+refs/heads/*:refs/remotes/origin/*'
        git -C "$WORK/$comp" checkout -q "$sha"
    else
        git -C "$WORK/$comp" fetch -q --depth 1 origin "$sha"
        git -C "$WORK/$comp" checkout -q FETCH_HEAD
    fi
    git -C "$WORK/$comp" submodule update --init --recursive --depth 1
    note "$comp ref=$ref commit=$(git -C "$WORK/$comp" rev-parse HEAD) mode=$MODE"
    endgroup
}

# meson_build <componente> [opções...] — compila e instala em $STAGE.
meson_build() {
    local comp="$1"; shift
    group "meson $comp"
    meson setup "$WORK/$comp/build" "$WORK/$comp" --prefix=/usr --libexecdir=lib --buildtype=release "$@"
    meson compile -C "$WORK/$comp/build"
    DESTDIR="$STAGE" meson install -C "$WORK/$comp/build"
    endgroup
}

# package <nome> — empacota $STAGE e registra bibliotecas necessárias.
package() {
    local name="$1"
    group "package $name"
    find "$STAGE" -type f \( -perm -u+x -o -name '*.so*' \) -exec sh -c \
        'head -c4 "$1" | grep -q ELF && strip --strip-unneeded "$1"' _ {} \; || true
    find "$STAGE" -type f \( -perm -u+x -o -name '*.so*' \) -exec sh -c \
        'head -c4 "$1" | grep -q ELF && readelf -d "$1"' _ {} \; \
        | sed -n 's/.*(NEEDED).*\[\(.*\)\]/\1/p' | sort -u > "$DIST/NEEDED.txt"
    pacman -Q > "$DIST/PACKAGES.txt"
    note "arch=$(uname -m) glibc=$(pacman -Q glibc | cut -d' ' -f2) gcc=$(pacman -Q gcc | cut -d' ' -f2)"
    tar --zstd -C "$STAGE" -cf "$DIST/$name-aarch64-alarm.tar.zst" .
    ls -lh "$DIST"
    endgroup
}
