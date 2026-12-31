# Omarchy-Rodin • staging privado offline (não é sessão pronta)

Base de código: lote 3 #150, commit `7e611b58c456ddc8ad782f5e65627d6f022a4197`. Quickshell compilado em CI 52981693180 (1321/1321 ações), recipe `7bf0d808a9e7f7e3c5b29f0c31fd1760baca67e0`; Hyprland/Aquamarine de CI 52900610319 (não recompilados); pacote perfil `omarchy-rodin-0.1.0-17-any.pkg.tar.zst`. Os SHA-256 oficiais/payloads estão embutidos no assembler; não podem ser substituídos por parâmetros de execução.

## Entradas

- Arquivos de CI **ZIP originais**, incluindo fonte/recibos, e pacote ALPM do perfil -17; todos retidos.
- Checkout ou cópia limpa do doador Cube-Oakley/omarchy-mobile `3887f8cd7439cd27974d2e0999fe1da9c1183869`. Só são lidos os 24 arquivos nomeados pelo manifest; cada entrada deve corresponder ao SHA fixo. Não executar instalador externo.
- EROFS históricos **sem montar**: `omarchy-combined.erofs` (SHA-256 856cd0d6…; 32.337.920 B) e o delta Plasma `runtime.erofs`/ `plasma-runtime-delta-lz4.erofs` (SHA-256 4b39545b…; 381.071.360 B). Podem ser omitidos para preparar somente componentes; o recibo terá `missing_erofs`. Nunca alterar ou substituir os originais.
- QA legado opcional: caminho **explícito** do diretório de staging `qa3` já conhecido. O assembler só lê os arquivos candidatos em `qml/`, `qml/kit/`, `modules/OmarchyMobile/` e `settings/`, registrando se são iguais à fonte, ao perfil ou diferentes. Nunca copia configurações do usuário, altera diretórios existentes ou executa o QA.

Pré-requisitos da máquina de desenvolvimento: usuário normal (não root), Python 3, GNU patch e zstd. Escolher um diretório novo, privado, fora dos inputs. Exemplo, substituindo os caminhos:

```sh
python3 -B packaging/omarchy-native/assemble-stage.py \
  --profile /caminho/omarchy-rodin-0.1.0-17-any.pkg.tar.zst \
  --quickshell-zip /caminho/quickshell-rodin-0.3.2-qt6.12.1-52981693180.zip \
  --hyprland-zip /caminho/hyprland-aquamarine-rodin-52900610319.zip \
  --donor /caminho/doador-pinado \
  --combined-erofs /caminho/omarchy-combined.erofs \
  --plasma-erofs /caminho/plasma-runtime-delta-lz4.erofs \
  --legacy-qa /caminho/qa3 \
  --out /caminho/novo-staging-rodin
```

A ferramenta cria somente a saída nova, depois de verificar os hashes; revalida os inputs após o preparo. Produz:

| Diretório | Escopo |
|---|---|
| `profile-package/` | Arquivos de receita extraídos do ALPM pinado |
| `profile-source/` | 24 arquivos transformados, precisamente os do manifest, incluindo 20 QML que conferem com o recibo do compilador Qt6.12.1 |
| `quickshell-candidate/opt/...` | Quickshell ARM64 privado, 77 arquivos regulares + link interno `qs`. Não executar o link absoluto no host |
| `hyprland-candidate/usr/...` | Hyprland e Aquamarine ARM64, symlinks do SONAME; a pasta `usr` é apenas interna ao candidato |
| `receipt.json` | SHA, entradas verificadas/faltantes, caminhos candidatos e matriz de mapeamento QA |

**Teste de replay real:** checkout esparso do commit do doador, ALPM -17, os dois ZIPs pinados preservados, 24 arquivos de fonte e 20 QML conferidos, 3 ELF AArch64, sem uso de hardware. Negativos recusaram saída preexistente, troca dos ZIPs e alteração de um arquivo do doador. EROFS não estavam na nuvem deste replay: o teste não os montou, não os reproduziu e não declarou um runtime completo.

## O que impede ativação agora

O QA anterior em `visual-qa/hyprland-native-render/private-session.sh` tem whitelist limitada de `profile/paths` e não contempla todos os novos caminhos (ex.: `qml/kit/*`). A origem e destino dos módulos QML, hooks IPC, Wisp, teclado e helpers Python requerem revisão explícita; não inferir nomes de scripts em seed/bin. `recipe.json` não é produzido: somente `receipt.json` documenta as linhas candidatas. O estágio **não** cria `profile/ACTIVE`, nem sessão, launch scripts, wrappers globais ou mounts.

Na futura sessão física autorizada, os roots históricos permanecem read-only; bind do Quickshell novo em prefixo privado e escolha do executável pelo caminho exato (não `qs` global). Rodar `--private-check-compat` e resolver dependências na raiz ARM64 efetiva; se Qt ou Aquamarine diferirem, interromper. Só depois provar import e visibilidade QML, gestos e painel. Não usar `mi_display`, não tocar partições ou boot, não inferir Mali/DSI do teste de monitor virtual. Remover o staging privado nunca remove os EROFS originais.
