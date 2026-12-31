# Glacier-Rodin: Home do primeiro uso

No Glacier Home 2.1, uma configuração sem itens é preenchida com discador, SMS, navegador e câmera do Nemo, sem verificar se existem no Arch. Este patch trabalha no modelo nativo da Home, antes da primeira gravação. Não é uma lista de nomes de aparência nem um script de desinstalação.

| Onde aparece | IDs candidatos exatos |
|---|---|
| Dock | `firefox.desktop`, `ai.opencode.desktop.dev.desktop`, `org.telegram.desktop.desktop`, `vlc.desktop` |
| Primeira página, sem apertar seis ícones na dock | `google-chrome.desktop`, `org.ladybird.Ladybird.desktop` |

Os seis são do [inventário de retomada](https://github.com/Deivisan/rodin-mobile-shell/blob/d97ec1f/docs/RETOMAR-RODIN-2026-12-31.md), **não a alegação de que todos estão instalados em cada runtime**. A sessão virtual de Omarchy via somente Firefox, Telegram e VLC.

A seleção segue o [desktop entry](https://specifications.freedesktop.org/desktop-entry-spec/latest/) da **sessão que está rodando**, não do PC anfitrião. GLib/GIO resolve cada ID nas camadas XDG e verifica visibilidade (`Hidden`, `NoDisplay`, filtros de ambiente), `TryExec` e a presença de um executável de `Exec` regular/executável. Não chama o app, o shell, D-Bus, pacman ou o Waydroid para testar. Ter um launcher presente **não** prova que um wrapper, navegador ou vídeo abrirá corretamente; codecs, plugins e execução real são outra aceitação. Não há atalho falso de Android, discador ou câmera.

- A variante Rodin reconhece a placa pelo campo `xiaomi,rodin` completo no DT. Em uma bancada de userspace isolada use `GLACIER_RODIN_DAILY_APPS=1`; `=0` mantém o padrão Nemo. Não definir globalmente.
- Só cria a Home se não existir `$XDG_CONFIG_HOME/glacier-home/homescreen.json`. Não repovoa uma dock que o usuário esvaziou; não reescreve arquivo existente, mesmo malformado. Sem candidatos, não grava nada. Não altera a gaveta completa, pacotes, arquivos de app nem dados pessoais. Um aplicativo instalado mais tarde segue acessível pela gaveta.
- Não precisa habilitar serviços nem de componentes da Jolla. Por não depender da mudança de cartões, o patch e a prova também rodam na base `8720011` sem o PR #68.

## Reproduzir sem aparelho

Em uma cópia **descartável, limpa**, do Glacier Home no commit `d155aeaefae6724adc5818a5560adfaf3af5b6fe`, com compilador C/C++, Qt6 Core & moc, gio-unix-2.0, pkg-config e Python 3:

```sh
P="$PWD/packaging/glacier-rodin/launcher"
G=/caminho/glacier-home
test "$(git -C "$G" rev-parse HEAD)" = d155aeaefae6724adc5818a5560adfaf3af5b6fe || exit 1
git -C "$G" apply --check "$P/glacier-2.1-rodin-first-run.patch" &&
git -C "$G" apply "$P/glacier-2.1-rodin-first-run.patch" &&
"$P/qa/run.sh" "$G"
```

A prova compila o **HomescreenAppModel real**, o seletor GIO e um executável mínimo que lê a saída do modelo e o JSON gravado. Em bancada x86_64 Qt 6.8.2/GLib 2.84: 7/7 testes (seis apps, entradas ocultas/ausentes, executáveis inválidos, precedência XDG, seleção exata, não sobrescrever e compatibilidade com o perfil anterior). São diretórios XDG controlados, não o catálogo do telefone. Próximo aceite: nova configuração temporária do Glacier em sessão isolada no Rodin, comparar dock/gaveta contra os desktop IDs daquela sessão e abrir cada presente. **DSI, toque e abertura dos apps: NOT_TESTED.**
