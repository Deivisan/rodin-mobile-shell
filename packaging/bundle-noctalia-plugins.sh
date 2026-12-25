#!/usr/bin/env bash
# bundle-noctalia-plugins.sh — instala plugins locais do Noctalia v5.8.0 no diretório de dados
# que o registry varre, para "noctalia config validate" e para a sessão.
#
# Caminho verificado no fonte v5.8.0:
#   src/scripting/plugin_source_paths.cpp  localSourceRoot() = FileUtils::dataDir() / "plugins"
#   lib/util/file_utils.h                  dataDir() = $NOCTALIA_DATA_HOME/noctalia
#                                          | $XDG_DATA_HOME/noctalia | $HOME/.local/share/noctalia
#   src/scripting/plugin_registry.cpp      scanDir(): cada SUBDIRETÓRIO direto da raiz com plugin.toml
#   src/scripting/plugin_manager.cpp       applyPluginSourcesToRegistry(): só carrega ids em [plugins].enabled
# Ou seja: <data>/noctalia/plugins/<qualquer-nome>/plugin.toml  (o id vem do manifest, não do nome).
#
# Uso:
#   bundle-noctalia-plugins.sh DEST_DATA_DIR [SRC_PLUGINS_DIR]
#     DEST_DATA_DIR  diretório que será usado como NOCTALIA_DATA_HOME (ou XDG_DATA_HOME)
#     SRC_PLUGINS_DIR padrão: <repo>/plugins/noctalia
#   bundle-noctalia-plugins.sh --stage STAGE_DIR [SRC_PLUGINS_DIR]
#     copia para STAGE_DIR/usr/share/rodin-mobile-shell/noctalia-plugins (para o tarball do CI)
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/.." && pwd)"

stage=false
if [ "${1:-}" = "--stage" ]; then
  stage=true
  shift
fi

dest="${1:?uso: bundle-noctalia-plugins.sh [--stage] DEST [SRC_PLUGINS_DIR]}"
src="${2:-$repo/plugins/noctalia}"

[ -d "$src" ] || { echo "erro: diretório de plugins não encontrado: $src" >&2; exit 1; }

if $stage; then
  target="$dest/usr/share/rodin-mobile-shell/noctalia-plugins"
else
  target="$dest/noctalia/plugins"
fi

mkdir -p "$target"
count=0
for dir in "$src"/*/; do
  [ -f "$dir/plugin.toml" ] || continue
  name="$(basename "$dir")"
  rm -rf "${target:?}/$name"
  cp -a "$dir" "$target/$name"
  id="$(sed -n 's/^[[:space:]]*id[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "$dir/plugin.toml" | head -n1)"
  echo "plugin instalado: $name (id=$id) -> $target/$name"
  count=$((count + 1))
done

[ "$count" -gt 0 ] || { echo "erro: nenhum plugin com plugin.toml em $src" >&2; exit 1; }
