# Recibo ALPM e launcher — Niri-Rodin 26.12-2

**Sem instalação.** O pacote de 11.508 bytes, SHA-256 `0a15ad969f7126d1671f7c0eb5a5cf630057328d056f43a2b8803f069b5c3a39`, contém oito arquivos de perfil; não incorpora o compositor nem drivers. Construído por makepkg 7.0.0 com o parser ARM64 real no check, testes lógicos e de descoberta/execução de desktop. Não se usou a instalação/DB local do usuário. `--nodeps` na criação da receita de scripts **não** foi usado como prova de resolução de dependências.

O resolvedor libalpm/pacman fez o teste separado: cópia privada dos catálogos e metadados de providers do [recibo do Sxmo](https://github.com/Deivisan/rodin-mobile-shell/tree/cad84b04bbce594f51df0166d92c49fda010466a/pkgbuilds/sxmo-rodin-runtime/closure), banco local vazio, `Architecture=aarch64`, ordem `rodin, core, extra, alarm`; repo-add acrescentou o pacote da amostra. Operação exclusiva de impressão de plano, sem `-Su`, download ou instalação:

```sh
pacman --config /caminho/da/copia/pacman.conf --noconfirm -Sp \
  --print-format '%r %n %v %s' rodin-libglvnd mesa-kbase-provider niri-rodin
```

| Plano no banco vazio | Pacotes | Bytes compactados somados | Escolhas relevantes |
|---|---:|---:|---|
| Perfil + providers do Rodin | 262 | 208.415.146 | Niri 26.12-1, Waybar 0.16.0-3, Squeekboard 1.43.1-6, Fuzzel 1.15.1-1, portal GTK 1.15.3-2, mesa-kbase-provider 26.3.0-1, rodin-libglvnd 1.7.1-1; **sem** mesa/libglvnd stock, llvm-libs ou portal COSMIC. |
| Negativo: mesmas dependências, sem o repositório/provedores Rodin (sem adicionar o perfil indisponível) | 266 | 260.881.320 | O resolvedor escolhe mesa 1:26.3.3-1, libglvnd 1.7.1-1 e llvm-libs 23.1.7-4. Este **não** é o caminho recomendado. |

Sem explicitar quem fornece `xdg-desktop-portal-impl`, a simulação selecionava COSMIC. O perfil pede o GTK suportado pelo `niri-portals.conf`; isso não certifica ScreenCast, câmera nem as APIs do portal GNOME. O tamanho não é o download incremental de um Arch já instalado. O pacote de metadados mesa-kbase-provider não carrega os DSOs do telefone: é indispensável existir a coorte compatível em /opt no DSI verdadeiro.

Plano textual SHA-256 `bc83dd9afb8928961e1955b9af93226fb7ba09eea8ee5b55e6f66b59be26ca02` ([conteúdo](arm64-closure.txt)); snapshot `core.db` `9461522e9f0ef73c956673134f28b7335dea6cf97f45efbb99674e2ac82c22fe`, `extra.db` `b05e8406c9bccd1b49f64c1eb630afa8a660d97a56001a7f39b0ba58a2d71595`, `alarm.db` `b6b07e8ade4c16762a2e69a925027faf44a0734115eca9e79428bf9cd721720a`. Não se sincronizou/altera a base do telefone.

O primeiro pacote quebrava a gaveta quando um ID opcional não existia porque em PyGObject o construtor C nulo **levanta TypeError**. O segundo executou o arquivo .desktop de teste do VLC com o ambiente do filho, descartou ausência, Hidden, NoDisplay, TryExec falho, aplicativo fora da lista, seleção inventada e coleção vazia. Não executou o VLC verdadeiro, não abriu um socket D-Bus neste runner nem mapeou uma janela. Próxima prova: uma única sessão com dois clientes reais + Visão por toque, OSK, DSI e rollback, conforme [README](../README.md).
