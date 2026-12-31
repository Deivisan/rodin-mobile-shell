# Teclado Rodin: prova do recurso e prova que ainda falta (#20)

O Shell móvel procura `br-mobile.json` para texto e `br-extended-mobile.json` para terminais. No ramo anterior, a linha de letras com ç somava **11 unidades**: além das dez teclas, sobravam as meias margens do modelo de nove. O terminal apontava para o layout `pt-extended-mobile.json` original, sem ç dedicado. O nome que o próprio upstream dá ao modelo-base é “Portuguese Brazil”; a diferença é o recurso efetivamente servido, não o país do autor.

O par novo tem dez unidades em **todas as 36 linhas dos oito níveis**, ç/Ç por toque nos dois contextos, acentos por pressão longa e idioma `pt_BR`. O terminal mantém a fileira Tab/Ctrl/Alt/setas e a sua barra inferior; no diário, a tecla Espaço mantém quatro unidades. Nada altera teclado físico, keymap do console ou uma preferência explícita de idioma.

**Reproduzir offline:** com o checkout exato e a etapa de preparação `apply.sh` descritos no [README](README.md), rode:

```sh
python3 configs/gnome-rodin/tests/probe-osk.py /caminho/para/gnome-shell-mobile-preparado
```

O teste compila o GResource de verdade (`glib-compile-resources`), extrai os recursos pelo caminho usado pelo Shell (`gresource`) e verifica larguras, ações e acentos. A configuração de sessão já existente foi confirmada com GLib em backend de memória: `GNOME-Rodin:GNOME` sem preferência inicia com `[('xkb', 'br')]`, GNOME comum não herda esse default.

**No aparelho:** abrir Configurações › Teclado com a sessão instalada, tocar a busca na tela, verificar que o seletor enumera Português (Brasil), digitar “ação, Ç.” no campo de uma aplicação GTK e testar Tab/Ctrl/setas em terminal. Confirmar texto no destino, não apenas uma imagem do teclado. Compilar o recurso não prova que IBus/Wayland abriu a OSK por toque nem resolve, sozinho, o diálogo vazio da captura.
