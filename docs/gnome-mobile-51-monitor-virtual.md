# GNOME Mobile 51.2.mobile.27 em monitor virtual (ARM64)

Prova de bancada, **não um teste físico**. O GNOME Shell e o Mutter móveis iniciaram juntos, renderizaram em um monitor de retrato e receberam eventos sintéticos de toque via Mutter RemoteDesktop. Nenhuma sessão existente, configuração do host, driver, kernel, slot ou painel do Rodin foi alterado.

## Entradas verificadas

| Entrada | Identidade |
|---|---|
| Receita ARM64 | [GitHub Actions #3, modo latest](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52874724010), árvore `7ae2bc30018742489e42827f25876ace33a1e0d5` |
| Shell | [`a5f4520d6237747c8503a5f018e977dc5b6ada44`](https://gitlab.gnome.org/World/MobileShell/gnome-shell-mobile/-/tree/a5f4520d6237747c8503a5f018e977dc5b6ada44), ramo `mobile-51` |
| Mutter | [`de2880b1d52ed13ab6db3492738be6cb8d3ca683`](https://gitlab.gnome.org/World/MobileShell/mutter-mobile/-/tree/de2880b1d52ed13ab6db3492738be6cb8d3ca683), ramo `mobile-51`; a versão precisa casar com a do Shell |
| ZIP do Actions | 7.210.115 bytes; SHA-256 `8177f262971acd68ad48ffc91fca4a0f87a4f787749f3bfcfb0a971f0094147e`; arquivo interno SHA-256 `b78a33c9cf5150c7b15d59bbcaa47978cb91e2e08c567c7f548af76a6a5272d6` |
| Rootfs-base Arch ARM | Tar sanitizado pré-existente do laboratório Android, SHA-256 `ce75b8b5befb068c5a2afc2cedc8db154dfba970beb9659cfaf7ab00c72a743a`; o chroot Android não foi executado |
| Runtime da prova | AArch64 em QEMU user 11.1.4/binfmt sobre x86_64, Bubblewrap 0.13.1, glibc 2.43, GLib 2.90.3, GJS 1.90.2, GTK 4.24.2, Mesa 26.3.3 software, PipeWire 1.6.12; sem dispositivos DRM |
| Sessão | UID comum 1000 dentro da sandbox; rootfs somente leitura durante prova; `Meta-0` 450×1.000 a 60 Hz; socket `rodin-gnome-nested`; rede desligada; buses D-Bus de sessão e sistema privados |

O ZIP não é uma instalação autossuficiente. Além de Shell e Mutter, o rootfs de bancada recebeu pacotes Arch Linux ARM assinados com as dependências do runtime: GNOME Session, GJS, GTK, GLVND/Mesa, Evolution Data Server, `wayland-utils`, WirePlumber e plugins GStreamer `gst-plugin-pipewire` e `gst-plugins-good`. A transação inicial estimou 386 MiB baixados e 1,94 GiB instalados. Isso inclui todas as dependências daquela bancada, não só o shell e não uma medição de RAM no telefone.

## Reproduzir o monitor isolado

1. Prepare um rootfs Arch ARM descartável (não o do aparelho) com os pacotes acima. Verifique o ZIP, o `BUILDINFO`, as dependências e os SHA-256 antes de extrair. O tar do bundle contém a árvore `usr/`; aplique-a **apenas dentro da raiz descartável** e atualize seu cache de schemas GLib.
2. Na raiz descartável, reserve os diretórios vazios `qa/`, `lab/` e crie `.rodin-gnome-lab-rootfs`. O usuário virtual `gnomeqa` é UID/GID 1000, com home `/home/gnome`; prepare-o na raiz descartável, não no PC.
3. Num host Linux com binfmt AArch64 e namespaces de usuário funcionais:

   ```sh
   visual-qa/gnome-mobile/run.sh "$ROOTFS_ARM64_DESCARTAVEL" "$EVIDENCIA_NOVA"
   ```

O runner inicia GNOME com `--wayland --headless --no-x11 --virtual-monitor=450x1000@60 --wayland-display=rodin-gnome-nested`. Verifica saída com `wayland-info` e Mutter DisplayConfig, captura PNGs via ScreenCast/PipeWire e envia toques por RemoteDesktop **no mesmo monitor privado**, sem abrir portas nem parear com qualquer sessão real. O fixture do bus privado retorna `Chassis=handset`, para exercitar o layout de telefone sem fingir que o laboratório tem hardware de telefone. O diretório de evidência recebe logs locais, não versionados.

## Limites da prova

- GPU Mali-G720, Mesa-kbase, scanout DSI, touch Goodix, desempenho no Rodin e telemetria física: **NÃO TESTADOS**. Software Mesa aparece exclusivamente na bancada do PC.
- GNOME Settings, modem, áudio físico, Wi-Fi, câmera, sensores, login, bloqueio e suspensão não são aprovados por esse ensaio. Serviços físicos do host não foram conectados aos buses de teste.
- A receita ainda usa GNOME Settings Daemon stock (`51.1-1`). O compilador de schemas ignorou `power-button-action='toggle-blank'` por valor inválido nessa versão. O upstream do [daemon móvel 51.2.mobile.27](https://gitlab.gnome.org/World/MobileShell/gnome-settings-daemon-mobile/-/tree/76459bdc9cc77d161d621b00fb10dbafec28d903) precisa de uma validação separada antes de trocar a sessão diária e assumir o botão Power.

## Evidência visual

Capturas reais do monitor virtual, sem pós-processamento, inspecionadas uma a uma. [SHA256SUMS](assets/gnome-mobile-51-virtual/SHA256SUMS).

| Caso | Resultado em bancada | Captura |
|---|---|---|
| Home inicial, layout de telefone | **PASS**: painel superior e dock em retrato; o aviso registra GDM intencionalmente ausente | [Home](assets/gnome-mobile-51-virtual/home.png) |
| Cliente gráfico Wayland | **PASS**: as duas janelas GTK foram mapeadas; uma aparece maximizada e separada na visão de recentes | [Janela GTK em retrato](assets/gnome-mobile-51-virtual/gtk-portrait.png) |
| Recentes por gesto | **PASS**: subir da borda inferior da janela ativa revelou a visão de recentes, com os dois clientes da fixture | [Recentes](assets/gnome-mobile-51-virtual/recents.png) |
| Grade de apps por segundo gesto | **PASS**: subir novamente mostrou a grade e miniaturas; apps da fixture aparecem com ícones depois de gerar o cache MIME | [Grade](assets/gnome-mobile-51-virtual/app-grid.png) |
| Teclado virtual | **PASS de abertura** na busca e no campo GTK com foco confirmado; o gesto sobre a tecla A mostrou a lista de acentos. **PARCIAL de digitação**: a tentativa não inseriu a letra A | [Teclado no app](assets/gnome-mobile-51-virtual/gtk-osk.png) · [Acentos](assets/gnome-mobile-51-virtual/gtk-osk-accents.png) · [Busca](assets/gnome-mobile-51-virtual/overview-osk-search.png) |
| Configurações | **PARCIAL**: GNOME Control Center 51.2.1 abriu o painel de monitores como terceira miniatura, mas o frame inspecionado não o mostrou em primeiro plano e o arraste superior não comprovou o painel rápido | [Miniatura do painel](assets/gnome-mobile-51-virtual/settings-thumbnail.png) |

A recuperação de cache MIME (`update-mime-database` dentro da raiz descartável) separou ícones ausentes por empacotamento de problemas do Shell. O Glycin avisou que seu isolamento interno não iniciou sob QEMU/bubblewrap; a sandbox externa permaneceu ativa e a prova só decodificou ativos do rootfs e da própria fixture. Nenhuma conclusão de segurança de produção decorre dessa prova.

### Contraprova focal de OSK

No mesmo ambiente e com o mesmo artefato, o primeiro toque selecionou o cartão da janela B e o segundo tocou o campo de texto já em tamanho integral. O callback GTK de entrada no foco disparou, e os frames mostram o teclado virtual e, após toque sintético na tecla A, o seletor de caracteres acentuados. O callback de mudança do texto **não** registrou uma inserção de A; não é prova de digitação. A nova tentativa de Configurações em primeiro plano também não fechou esse caso.

Para isolar essa entrada, use `visual-qa/gnome-mobile/run.sh "$ROOTFS_ARM64_DESCARTAVEL" "$EVIDENCIA_NOVA" focus`. O cenário publicado reaproveita o mesmo pipeline D-Bus/PipeWire; o auxiliar focal efetivamente executado antes da consolidação tem SHA-256 `503299748ff319613f9add342eae781451da43c087bdd36e9c01d1c9b5a7e46c`. A sequência termina sem interagir com controles de energia, rede ou áudio.
