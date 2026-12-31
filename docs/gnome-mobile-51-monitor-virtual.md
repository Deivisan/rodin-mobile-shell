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

## Adendo: Rodin físico, ARM64 nativo — 31/12/2026 UTC

**PASS limitado: início do GNOME Mobile 51.2.mobile.27 e uma captura real do
monitor virtual Meta-0 no próprio POCO X7 Pro Rodin.** Não é QEMU nessa etapa.
O compositor principal, o DSI, os pacotes de sistema e o kernel permaneceram
intocados. A sessão privada termina; não equivale a um login principal pronto.

![GNOME Mobile executando no Rodin, monitor Meta-0 real de 450×1000](assets/gnome-mobile-51-native/00-home.png)

A imagem acima é um PNG capturado pelo ScreenCast do Mutter e PipeWire,
diretamente da sessão; não é renderização de mockup nem foto do painel DSI.
O aviso de bloqueio de tela desativado é real: não havia GDM nessa sessão
isolada. O papel de parede usa a marca Arch do projeto Rodin.

### Recibo resumido

| Item | Estado |
|---|---|
| Hardware | POCO X7 Pro (Rodin), AArch64, kernel 6.6.166 |
| Shell e Mutter | 51.2.mobile.27, artefato CI 52874724010 |
| Hashes críticos | PASS 7/7, binários do shell/compositor/apps e libmutter |
| Monitor D-Bus | PASS, Meta-0 450×1000, 60 Hz, escala 1 |
| Wayland | PASS, socket privado rodin-gnome-nested, sem XWayland |
| Captura | PASS, PNG original 450×1000 RGBA, 48.987 bytes |
| GPU | NÃO TESTADO; llvmpipe software isolado, sem DRI/Mali |
| Settings, Files, gestos, OSK, tiling | NÃO TESTADO nesta execução nativa |
| Tela de bloqueio/GDM, rádio, sensores, touch físico, DSI | NÃO TESTADO |
| Transporte do laboratório | Interrompido por timeout do monitor SSH; encerramento verificado, MainPID=0 |

Execução em userspace ARM64 descartável, bwrap com namespaces e rede privados,
HOME/XDG/D-Bus independentes e sem dispositivos gráficos, áudio ou input físicos.
CPU limitada a um núcleo little (cpu0, capacidade 697), CPUQuota=50%, nice 15,
llvmpipe com uma thread. Comando do compositor:

```sh
gnome-shell --wayland --headless --no-x11 \
  --virtual-monitor=450x1000@60 --wayland-display=rodin-gnome-nested
```

A primeira transferência do runtime (SHA-256
b49db6ddb62cce9cc815343770e34e959f37aef00c984fee506bf03970f9358e)
foi verificada integralmente, mas a preparação disparou o monitor térmico
ao reportar pico SoC 80,825 °C (bateria 35,4 °C). Nenhuma sessão GNOME iniciou
nessa primeira tentativa. Após retorno à faixa de 44–45 °C e autorização
coordenada, retomaram-se apenas os hashes críticos, sem repetir a extração.
A segunda execução partiu de 44,615 °C/35,9 °C e as últimas cinco amostras
variaram entre 48,912 e 51,637 °C, antes do timeout SSH. Não há amostra
contínua no intervalo do timeout; não é evidência de proteção térmica eficaz.
O encerramento da unidade própria foi confirmado com retorno do SSH;
MainPID=0, sem processos GNOME do teste, SoC 47,147 °C/bateria 35,9 °C.
Não foi feita nenhuma tentativa de continuar gestos depois do incidente.

Os [recibos e hashes](assets/gnome-mobile-51-native/SHA256SUMS) preservam o
PNG original, estado do monitor, hashes críticos e amostras térmicas.

### Galeria de uso real — retomada paralela, monitor virtual do Rodin

A sessão nativa foi retomada em um monitor independente, com transporte SSH
multiplexado e guardião térmico local a cada 2 s. Capturas são PNGs originais
do próprio monitor. Nenhum teste de tela física ou aceleração GPU.

| Captura | Observação |
|---|---|
| [Displays](assets/gnome-mobile-51-native/gallery/02-display.png) | Resolução real do monitor 450×1000, 60 Hz, retrato |
| [Night Light](assets/gnome-mobile-51-native/gallery/03-night-light.png) | Indisponível no monitor/renderer isolado |
| [Keyboard](assets/gnome-mobile-51-native/gallery/04-keyboard.png) | Seleção de fontes e atalhos; OSK físico não testado |
| [Multitasking](assets/gnome-mobile-51-native/gallery/05-multitasking.png) | Controles para hot corner, resize e workspaces |
| [Mouse & Touchpad](assets/gnome-mobile-51-native/gallery/06-mouse-touchpad.png) | Preferência de botão; não valida touch físico |
| [Accessibility](assets/gnome-mobile-51-native/gallery/07-accessibility.png) | Categorias de acessibilidade reais |
| [Appearance](assets/gnome-mobile-51-native/gallery/08-appearance.png) | Dark, estilo e cores |
| [Notifications](assets/gnome-mobile-51-native/gallery/09-notifications.png) | Preferências de notificação |
| [Apps](assets/gnome-mobile-51-native/gallery/10-applications.png) | Falta parental controls; listagem indisponível |
| [Power](assets/gnome-mobile-51-native/gallery/11-power.png) | Política de tela do shell isolado, não controle de energia do hardware |
| [Sound](assets/gnome-mobile-51-native/gallery/12-sound.png) | Sem dispositivos de som expostos ao sandbox |

Dois estados explicitamente indisponíveis e um painel de som sem dispositivos
não representam funções validadas. A galeria continua distinta das capturas QEMU.

| Captura adicional | Observação |
|---|---|
| [About](assets/gnome-mobile-51-native/gallery/13-about.png) | GNOME 51.2.mobile.27, Arch Linux ARM 64-bit, 10,6 GiB, software rendering |
| [Region & Language](assets/gnome-mobile-51-native/gallery/14-region-language.png) | Interface de idioma e formatos; não configura login do host |
| [Search](assets/gnome-mobile-51-native/gallery/15-search.png) | Busca de apps e locais |
| [Privacy & Security](assets/gnome-mobile-51-native/gallery/16-privacy.png) | Categorias de privacidade e segurança, sem teste de câmera |
| [System](assets/gnome-mobile-51-native/gallery/17-system.png) | Acesso às categorias de sistema do userspace isolado |
| [Files](assets/gnome-mobile-51-native/gallery/18-files-project.png) | Nautilus em primeiro plano com três documentos de QA |
| [Console](assets/gnome-mobile-51-native/gallery/19-console.png) | Terminal KGX real em primeiro plano |

A captura About confirma informações reportadas pela sessão, não mede a GPU física.

| Captura adicional | Observação |
|---|---|
| [Appearance Light](assets/gnome-mobile-51-native/gallery/24-light-appearance.png) | Alteração real de tema via controle na UI |
| [Light / Orange](assets/gnome-mobile-51-native/gallery/25-light-orange-accent.png) | Alteração real de accent em tema claro |
| [Dark / Orange](assets/gnome-mobile-51-native/gallery/26-dark-orange-accent.png) | Retorno real para dark mantendo accent |

O accent retornou ao azul após a captura, no ambiente descartável. A sessão
gerou também capturas duplicadas (Console sem alteração e Appearance após
restaurar); não foram contadas nem publicadas. Nesta etapa são 22 estados
visuais distintos, contando o home original e 21 estados nesta galeria.
Dois estados claros, demais escuros. Night Light e Apps não disponíveis,
Sound sem dispositivos: são evidência de limitações, não funções aprovadas.

O guardião local publicou 74 amostras ao longo desta retomada, com SoC máximo
58,719 °C e bateria máxima 36,4 °C, sem ultrapassar o teto do ensaio atualizado
pelo proprietário (SoC 90°C; bateria 39°C). A sessão usou CPU little1,
CPUQuota=50%, llvmpipe de uma thread e stream 1 FPS, independente do Plasma.
Nenhuma política térmica do sistema foi modificada. O término observou remoção
da sessão de controle remoto após clique no indicador da barra (causa provável,
não prova de crash), e os dois serviços isolados foram confirmados inativos.
O monitor de captura não passou pelo painel físico. Tiling e gestos seguem
pendentes de prova.

### Galeria final: 34 estados nativos distintos, split e gestos

A terceira rodada priorizou estados ainda não registrados. O compositor permaneceu
o GNOME Mobile 51.2.mobile.27 em hardware Rodin, ARM64 nativo, saída Meta-0
isolada. A imagem abaixo mostra **duas aplicações reais em split vertical**,
sem composição: Console (KGX) em cima e Nautilus embaixo.

![Split nativo no Rodin: Console e Files](assets/gnome-mobile-51-native/gallery/37-split-foreground.png)

| Captura adicional | Observação |
|---|---|
| [Files Home](assets/gnome-mobile-51-native/gallery/30-files-home-clean.png) | Home privado, quatro diretórios |
| [Files list view](assets/gnome-mobile-51-native/gallery/31-files-list-view.png) | Mudança de visualização por clique no controle do Nautilus |
| [Pictures](assets/gnome-mobile-51-native/gallery/32-files-pictures.png) | Arquivo do wallpaper Arch real |
| [Overview](assets/gnome-mobile-51-native/gallery/34-overview.png) | Super abriu overview com apps reais |
| [App grid](assets/gnome-mobile-51-native/gallery/35-app-grid.png) | Launcher e previews de workspaces; contém fixtures identificadas |
| [Split preview](assets/gnome-mobile-51-native/gallery/36-split-attempt.png) | Arraste real de Console sobre Files; preview com duas metades |
| [Split foreground](assets/gnome-mobile-51-native/gallery/37-split-foreground.png) | PASS: Console e Files no mesmo workspace, metade superior/inferior |
| [Add Input Source](assets/gnome-mobile-51-native/gallery/40-keyboard-input-source.png) | Diálogo real de fontes de teclado |
| [Input source search](assets/gnome-mobile-51-native/gallery/41-input-sources-expanded.png) | Pesquisa de idiomas |
| [Input layouts](assets/gnome-mobile-51-native/gallery/42-input-layout-options.png) | Lista efetiva de layouts (não prova ABNT2 aplicado/OSK) |
| [Notifications shade](assets/gnome-mobile-51-native/gallery/43-shade-swipe.png) | PASS: swipe de cima/centro abriu notificações |
| [Quick Settings](assets/gnome-mobile-51-native/gallery/44-quick-settings-swipe.png) | PASS: swipe de cima/direita abriu controles; rádios/áudio ausentes no ambiente isolado |

**Reprodução do split no monitor 450×1000:** abrir Files e Console, pressionar
Super, clicar Mostrar Aplicativos (345,950), arrastar o thumbnail do Console
de (225,215) para (121,262), depois clicar no preview (224,200). As duas
janelas aparecem em metades distintas. A tentativa de arrastar a divisória
de (225,516) para (225,390) desfez o split; portanto **resize granular não
foi aprovado**. Não é prova de gesto no painel Goodix físico: a entrada usada
foi a API de RemoteDesktop do Mutter no monitor virtual.

**Reprodução de gestos:** swipe sintético de toque via Mutter, (225,2)→(225,500)
para as notificações, swipe inverso a partir de (225,985) para fechá-las,
(444,1)→(444,500) para Quick Settings. Sem clicar no indicador de captura.
Não há teste de Wi-Fi, Bluetooth, áudio, GDM ou desbloqueio.

Esta rodada encerrou voluntariamente com 80 amostras de temperatura:
máximo SoC 57,337 °C, bateria 36,6 °C, última leitura 47,621 °C/36,6 °C,
sem disparar watchdog. Os dois serviços temporários foram confirmados
inativos e o lease independente removido. A soma é **34 estados visuais
distintos (home original + 33 na galeria)**, com dois claros e 32 escuros.
Capturas duplicadas, sobrepostas e tentativa de resize sem êxito foram excluídas
da contagem. Três painéis exibem indisponibilidades (Night Light, Apps, Sound);
são estados diagnósticos, não funções aprovadas. Portanto há pelo menos
31 estados visuais positivos ou informativos sem contar os três bloqueios.
A evidência não certifica desempenho da Mali nem estabilidade no painel físico.

[Hashes dos 33 PNGs da galeria e telemetria](assets/gnome-mobile-51-native/gallery/SHA256SUMS).
