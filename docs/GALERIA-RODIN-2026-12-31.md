# 📱 Rodin — galeria viva de provas visuais

**Meta: pelo menos 30 capturas distintas, úteis e legíveis por interface executada no próprio POCO X7 Pro Rodin**, priorizando a aparência escura e incluindo testes pontuais em tema claro. Clique numa miniatura para abrir o PNG original.

> [!NOTE]
> A galeria principal conta exclusivamente capturas de sessões ARM64 **executadas no Rodin**. Um monitor virtual no telefone não é o painel físico DSI; renderização por software não demonstra Mali. A seção de bancada no PC continua disponível como histórico, mas suas imagens nunca entram nessa meta.

## Progresso no aparelho

| Interface | PNGs nativos únicos | Meta | Evidência publicada |
|---|---:|---:|---|
| Umbriel + Noctalia | 0 | 30 | Nenhuma captura nova neste catálogo nativo |
| [Plasma Mobile](#plasma-mobile--15-capturas-nativas) | **15** | 30 | ✅ Home, Configurações, apps e tiling vertical comandado pelo KWin |
| [GNOME Mobile](#gnome-mobile--34-capturas-nativas) | **34** | ✅ 30/30 | Meta visual atingida: 31 estados positivos/informativos + 3 diagnósticos de indisponibilidade |
| Phosh | 0 | 30 | Pendente |
| [Omarchy Mobile](#omarchy-mobile--4-capturas-nativas) | **4** | 30 | 🟠 QML em KWin; sessão Hyprland pendente |
| Sailfish | 0 | 30 | Pendente |
| **Total atual** | **53** | — | 0 do painel DSI; 53 de monitores virtuais no Rodin |

A tabela mede **capturas publicadas**, não completude do port. Uma cena inicial repetida, mudança apenas de relógio ou tema e quadro vazio sem finalidade de teste não podem inflar a contagem. Para cada interface, cobrir home, apps, recentes, controles rápidos, configurações, teclado, gestos e janelas separadamente apenas quando houver evidência real. Testes adicionais dependem de ambiente e autorização adequados.

## GNOME Mobile — 34 capturas nativas

**Rodin real, não QEMU:** GNOME Mobile 51.2.mobile.27, Mutter, monitor virtual Meta-0 de 450×1000 a 60 Hz, software. [Recibo do primeiro Home](https://github.com/Deivisan/rodin-mobile-shell/blob/becea7321a1a8a8f7f5398b7d7f1991963e31ace/docs/gnome-mobile-51-monitor-virtual.md) · [Recibo de Configurações, split e gestos](https://github.com/Deivisan/rodin-mobile-shell/blob/8f8a349e9a86c66880659625262fe0ec042e03ed/docs/gnome-mobile-51-monitor-virtual.md#galeria-final-34-estados-nativos-distintos-split-e-gestos).

Nesta retomada, o Control Center renderizou as páginas em **tema escuro** no próprio dispositivo. As capturas de indisponibilidade (luz noturna, listagem de apps e som) são evidências diagnósticas distintas, não recursos aprovados. **32 imagens em tema escuro e 2 em tema claro**; alteração real de tema/acento demonstrada e revertida no ambiente isolado. A meta visual foi atingida, mesmo excluindo os 3 painéis de indisponibilidade. Não é certificação de funcionamento do hardware.

| **01 · Home** | **02 · Monitores** | **03 · Luz noturna** | **04 · Teclado** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/00-home.png"><img src="assets/galeria-rodin-nativo/gnome/00-home.png" width="190" alt="01 · Home: ✅ Compositor iniciou; aviso real sem GDM" title="01 · Home"></a><br><sub>✅ Compositor iniciou; aviso real sem GDM</sub> | <a href="assets/galeria-rodin-nativo/gnome/02-display.png"><img src="assets/galeria-rodin-nativo/gnome/02-display.png" width="190" alt="02 · Monitores: ✅ 450×1000 a 60 Hz na saída virtual" title="02 · Monitores"></a><br><sub>✅ 450×1000 a 60 Hz na saída virtual</sub> | <a href="assets/galeria-rodin-nativo/gnome/03-night-light.png"><img src="assets/galeria-rodin-nativo/gnome/03-night-light.png" width="190" alt="03 · Luz noturna: ⚠️ Indisponível neste ambiente" title="03 · Luz noturna"></a><br><sub>⚠️ Indisponível neste ambiente</sub> | <a href="assets/galeria-rodin-nativo/gnome/04-keyboard.png"><img src="assets/galeria-rodin-nativo/gnome/04-keyboard.png" width="190" alt="04 · Teclado: ✅ Fontes e atalhos; digitação ainda não testada" title="04 · Teclado"></a><br><sub>✅ Fontes e atalhos; digitação ainda não testada</sub> |

| **05 · Multitarefa** | **06 · Mouse e touchpad** | **07 · Acessibilidade** | **08 · Aparência** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/05-multitasking.png"><img src="assets/galeria-rodin-nativo/gnome/05-multitasking.png" width="190" alt="05 · Multitarefa: ✅ Configuração de workspaces; tiling não testado" title="05 · Multitarefa"></a><br><sub>✅ Configuração de workspaces; tiling não testado</sub> | <a href="assets/galeria-rodin-nativo/gnome/06-mouse-touchpad.png"><img src="assets/galeria-rodin-nativo/gnome/06-mouse-touchpad.png" width="190" alt="06 · Mouse e touchpad: ✅ Preferências exibidas; não prova toque físico" title="06 · Mouse e touchpad"></a><br><sub>✅ Preferências exibidas; não prova toque físico</sub> | <a href="assets/galeria-rodin-nativo/gnome/07-accessibility.png"><img src="assets/galeria-rodin-nativo/gnome/07-accessibility.png" width="190" alt="07 · Acessibilidade: ✅ Categorias reais de acessibilidade" title="07 · Acessibilidade"></a><br><sub>✅ Categorias reais de acessibilidade</sub> | <a href="assets/galeria-rodin-nativo/gnome/08-appearance.png"><img src="assets/galeria-rodin-nativo/gnome/08-appearance.png" width="190" alt="08 · Aparência: ✅ Estilo escuro e cores na interface" title="08 · Aparência"></a><br><sub>✅ Estilo escuro e cores na interface</sub> |

| **09 · Notificações** | **10 · Aplicativos** | **11 · Energia** | **12 · Áudio** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/09-notifications.png"><img src="assets/galeria-rodin-nativo/gnome/09-notifications.png" width="190" alt="09 · Notificações: ✅ Preferências; entrega de alertas não validada" title="09 · Notificações"></a><br><sub>✅ Preferências; entrega de alertas não validada</sub> | <a href="assets/galeria-rodin-nativo/gnome/10-applications.png"><img src="assets/galeria-rodin-nativo/gnome/10-applications.png" width="190" alt="10 · Aplicativos: ⚠️ Lista indisponível; falta parental controls" title="10 · Aplicativos"></a><br><sub>⚠️ Lista indisponível; falta parental controls</sub> | <a href="assets/galeria-rodin-nativo/gnome/11-power.png"><img src="assets/galeria-rodin-nativo/gnome/11-power.png" width="190" alt="11 · Energia: ✅ Política da sessão; não consumo/carga do aparelho" title="11 · Energia"></a><br><sub>✅ Política da sessão; não consumo/carga do aparelho</sub> | <a href="assets/galeria-rodin-nativo/gnome/12-sound.png"><img src="assets/galeria-rodin-nativo/gnome/12-sound.png" width="190" alt="12 · Áudio: ⚠️ Nenhum dispositivo exposto; áudio não provado" title="12 · Áudio"></a><br><sub>⚠️ Nenhum dispositivo exposto; áudio não provado</sub> |

| **13 · Sobre** | **14 · Região e idioma** | **15 · Busca** | **16 · Privacidade** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/13-about.png"><img src="assets/galeria-rodin-nativo/gnome/13-about.png" width="190" alt="13 · Sobre: ✅ GNOME/ALARM e renderer por software" title="13 · Sobre"></a><br><sub>✅ GNOME/ALARM e renderer por software</sub> | <a href="assets/galeria-rodin-nativo/gnome/14-region-language.png"><img src="assets/galeria-rodin-nativo/gnome/14-region-language.png" width="190" alt="14 · Região e idioma: ✅ Idioma/formatos no sandbox" title="14 · Região e idioma"></a><br><sub>✅ Idioma/formatos no sandbox</sub> | <a href="assets/galeria-rodin-nativo/gnome/15-search.png"><img src="assets/galeria-rodin-nativo/gnome/15-search.png" width="190" alt="15 · Busca: ✅ Preferências de pesquisa" title="15 · Busca"></a><br><sub>✅ Preferências de pesquisa</sub> | <a href="assets/galeria-rodin-nativo/gnome/16-privacy.png"><img src="assets/galeria-rodin-nativo/gnome/16-privacy.png" width="190" alt="16 · Privacidade: ✅ Categorias; câmera não validada" title="16 · Privacidade"></a><br><sub>✅ Categorias; câmera não validada</sub> |

| **17 · Sistema** | **18 · Arquivos** | **19 · Console** | **20 · Claro** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/17-system.png"><img src="assets/galeria-rodin-nativo/gnome/17-system.png" width="190" alt="17 · Sistema: ✅ Acesso às categorias" title="17 · Sistema"></a><br><sub>✅ Acesso às categorias</sub> | <a href="assets/galeria-rodin-nativo/gnome/18-files-project.png"><img src="assets/galeria-rodin-nativo/gnome/18-files-project.png" width="190" alt="18 · Arquivos: ✅ Nautilus exibe três arquivos QA" title="18 · Arquivos"></a><br><sub>✅ Nautilus exibe três arquivos QA</sub> | <a href="assets/galeria-rodin-nativo/gnome/19-console.png"><img src="assets/galeria-rodin-nativo/gnome/19-console.png" width="190" alt="19 · Console: ✅ Terminal KGX aberto" title="19 · Console"></a><br><sub>✅ Terminal KGX aberto</sub> | <a href="assets/galeria-rodin-nativo/gnome/24-light-appearance.png"><img src="assets/galeria-rodin-nativo/gnome/24-light-appearance.png" width="190" alt="20 · Claro: ✅ Tema claro aplicado" title="20 · Claro"></a><br><sub>✅ Tema claro aplicado</sub> |

| **21 · Claro / laranja** | **22 · Escuro / laranja** |
|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/25-light-orange-accent.png"><img src="assets/galeria-rodin-nativo/gnome/25-light-orange-accent.png" width="190" alt="21 · Claro / laranja: ✅ Acento laranja aplicado" title="21 · Claro / laranja"></a><br><sub>✅ Acento laranja aplicado</sub> | <a href="assets/galeria-rodin-nativo/gnome/26-dark-orange-accent.png"><img src="assets/galeria-rodin-nativo/gnome/26-dark-orange-accent.png" width="190" alt="22 · Escuro / laranja: ✅ Volta ao escuro mantendo acento" title="22 · Escuro / laranja"></a><br><sub>✅ Volta ao escuro mantendo acento</sub> |


| **23 · Files / Home** | **24 · Files / Lista** | **25 · Imagens** | **26 · Overview** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/30-files-home-clean.png"><img src="assets/galeria-rodin-nativo/gnome/30-files-home-clean.png" width="190" alt="23 · Files / Home: ✅ Quatro diretórios do ambiente privado" title="23 · Files / Home"></a><br><sub>✅ Quatro diretórios do ambiente privado</sub> | <a href="assets/galeria-rodin-nativo/gnome/31-files-list-view.png"><img src="assets/galeria-rodin-nativo/gnome/31-files-list-view.png" width="190" alt="24 · Files / Lista: ✅ Alteração real de visualização" title="24 · Files / Lista"></a><br><sub>✅ Alteração real de visualização</sub> | <a href="assets/galeria-rodin-nativo/gnome/32-files-pictures.png"><img src="assets/galeria-rodin-nativo/gnome/32-files-pictures.png" width="190" alt="25 · Imagens: ✅ Arquivo do wallpaper Arch" title="25 · Imagens"></a><br><sub>✅ Arquivo do wallpaper Arch</sub> | <a href="assets/galeria-rodin-nativo/gnome/34-overview.png"><img src="assets/galeria-rodin-nativo/gnome/34-overview.png" width="190" alt="26 · Overview: ✅ Atalho Super, apps reais na visão geral" title="26 · Overview"></a><br><sub>✅ Atalho Super, apps reais na visão geral</sub> |

| **27 · Aplicativos** | **28 · Prévia do split** | **29 · Tiling vertical** | **30 · Nova fonte** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/35-app-grid.png"><img src="assets/galeria-rodin-nativo/gnome/35-app-grid.png" width="190" alt="27 · Aplicativos: ✅ Launcher e previews; inclui fixtures identificadas" title="27 · Aplicativos"></a><br><sub>✅ Launcher e previews; inclui fixtures identificadas</sub> | <a href="assets/galeria-rodin-nativo/gnome/36-split-attempt.png"><img src="assets/galeria-rodin-nativo/gnome/36-split-attempt.png" width="190" alt="28 · Prévia do split: ✅ Arraste sintético: Console sobre Files" title="28 · Prévia do split"></a><br><sub>✅ Arraste sintético: Console sobre Files</sub> | <a href="assets/galeria-rodin-nativo/gnome/37-split-foreground.png"><img src="assets/galeria-rodin-nativo/gnome/37-split-foreground.png" width="190" alt="29 · Tiling vertical: ✅ Console em cima, Files embaixo" title="29 · Tiling vertical"></a><br><sub>✅ Console em cima, Files embaixo</sub> | <a href="assets/galeria-rodin-nativo/gnome/40-keyboard-input-source.png"><img src="assets/galeria-rodin-nativo/gnome/40-keyboard-input-source.png" width="190" alt="30 · Nova fonte: ✅ Diálogo de idioma/layout" title="30 · Nova fonte"></a><br><sub>✅ Diálogo de idioma/layout</sub> |

| **31 · Buscar idioma** | **32 · Layouts** | **33 · Notificações** | **34 · Controles rápidos** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/gnome/41-input-sources-expanded.png"><img src="assets/galeria-rodin-nativo/gnome/41-input-sources-expanded.png" width="190" alt="31 · Buscar idioma: ✅ Campo de pesquisa de idiomas" title="31 · Buscar idioma"></a><br><sub>✅ Campo de pesquisa de idiomas</sub> | <a href="assets/galeria-rodin-nativo/gnome/42-input-layout-options.png"><img src="assets/galeria-rodin-nativo/gnome/42-input-layout-options.png" width="190" alt="32 · Layouts: ✅ Lista; ABNT2 aplicado não provado" title="32 · Layouts"></a><br><sub>✅ Lista; ABNT2 aplicado não provado</sub> | <a href="assets/galeria-rodin-nativo/gnome/43-shade-swipe.png"><img src="assets/galeria-rodin-nativo/gnome/43-shade-swipe.png" width="190" alt="33 · Notificações: ✅ Swipe sintético superior/centro" title="33 · Notificações"></a><br><sub>✅ Swipe sintético superior/centro</sub> | <a href="assets/galeria-rodin-nativo/gnome/44-quick-settings-swipe.png"><img src="assets/galeria-rodin-nativo/gnome/44-quick-settings-swipe.png" width="190" alt="34 · Controles rápidos: ✅ Swipe superior/direita; serviços reais não provados" title="34 · Controles rápidos"></a><br><sub>✅ Swipe superior/direita; serviços reais não provados</sub> |

**Novo:** dois apps reais em split vertical por arraste sintético no próprio Rodin; shade e controles rápidos abertos por swipes sintéticos. A tentativa de arrastar a divisória desfez o split; resize granular **não aprovado**. Ainda pendem toque físico/Goodix, digitação, ABNT2 aplicado, lockscreen, DSI, GPU Mali, sensores e serviços reais de energia/rádio. Mostrar configurações não comprova seus efeitos no hardware.

## Plasma Mobile — 15 capturas nativas

**Rodin real, não QEMU:** Plasma Mobile 6.8.4, KWin virtual 450×1000 a 60 Hz, BreezeDark, software. [Recibo da execução nativa e galeria C](https://github.com/Deivisan/rodin-mobile-shell/blob/27d5b5aba91fda4ce9efaf17f989012f95976c0e/docs/plasma-mobile-native-20261231.md).

O lote C demonstrou apps de verdade e layout de duas janelas distintas, **uma em cima e a outra embaixo**, por quick tile do KWin. A ação foi comandada pelo script do compositor, não por gesto de toque. O tema claro tentado não mudou os pixels e foi excluído; são 15 estados em tema escuro.

| **01 · Home** | **02 · Launcher** | **03 · Configurações** | **04 · Navegação** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/plasma/01-home.png"><img src="assets/galeria-rodin-nativo/plasma/01-home.png" width="190" alt="01 · Home: ✅ Primeiro frame, barra e navegação" title="01 · Home"></a><br><sub>✅ Primeiro frame, barra e navegação</sub> | <a href="assets/galeria-rodin-nativo/plasma/02-launcher.png"><img src="assets/galeria-rodin-nativo/plasma/02-launcher.png" width="190" alt="02 · Launcher: ✅ Gaveta com apps disponíveis" title="02 · Launcher"></a><br><sub>✅ Gaveta com apps disponíveis</sub> | <a href="assets/galeria-rodin-nativo/plasma/03-settings.png"><img src="assets/galeria-rodin-nativo/plasma/03-settings.png" width="190" alt="03 · Configurações: ✅ Hub de configurações" title="03 · Configurações"></a><br><sub>✅ Hub de configurações</sub> | <a href="assets/galeria-rodin-nativo/plasma/04-navigation.png"><img src="assets/galeria-rodin-nativo/plasma/04-navigation.png" width="190" alt="04 · Navegação: ✅ Preferências de toque e botões; não gesto real" title="04 · Navegação"></a><br><sub>✅ Preferências de toque e botões; não gesto real</sub> |

| **05 · Shell** | **06 · Teclado** | **07 · Sistema** | **08 · Energia** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/plasma/05-shell-settings.png"><img src="assets/galeria-rodin-nativo/plasma/05-shell-settings.png" width="190" alt="05 · Shell: ✅ Preferências de animações, painel e barra" title="05 · Shell"></a><br><sub>✅ Preferências de animações, painel e barra</sub> | <a href="assets/galeria-rodin-nativo/plasma/06-keyboard-settings.png"><img src="assets/galeria-rodin-nativo/plasma/06-keyboard-settings.png" width="190" alt="06 · Teclado: ✅ Configuração do OSK; digitação pendente" title="06 · Teclado"></a><br><sub>✅ Configuração do OSK; digitação pendente</sub> | <a href="assets/galeria-rodin-nativo/plasma/07-device-info.png"><img src="assets/galeria-rodin-nativo/plasma/07-device-info.png" width="190" alt="07 · Sistema: ✅ Informações da sessão nativa" title="07 · Sistema"></a><br><sub>✅ Informações da sessão nativa</sub> | <a href="assets/galeria-rodin-nativo/plasma/08-power.png"><img src="assets/galeria-rodin-nativo/plasma/08-power.png" width="190" alt="08 · Energia: ✅ Preferências; não energia física" title="08 · Energia"></a><br><sub>✅ Preferências; não energia física</sub> |

| **09 · Notificações** | **10 · Hora e data** | **11 · Cores** | **12 · Arquivos** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/plasma/09-notifications.png"><img src="assets/galeria-rodin-nativo/plasma/09-notifications.png" width="190" alt="09 · Notificações: ✅ Painel de preferências" title="09 · Notificações"></a><br><sub>✅ Painel de preferências</sub> | <a href="assets/galeria-rodin-nativo/plasma/10-time.png"><img src="assets/galeria-rodin-nativo/plasma/10-time.png" width="190" alt="10 · Hora e data: ✅ Ajustes disponíveis" title="10 · Hora e data"></a><br><sub>✅ Ajustes disponíveis</sub> | <a href="assets/galeria-rodin-nativo/plasma/11-colors.png"><img src="assets/galeria-rodin-nativo/plasma/11-colors.png" width="190" alt="11 · Cores: ✅ Painel de esquemas Breeze" title="11 · Cores"></a><br><sub>✅ Painel de esquemas Breeze</sub> | <a href="assets/galeria-rodin-nativo/plasma/12-file-manager.png"><img src="assets/galeria-rodin-nativo/plasma/12-file-manager.png" width="190" alt="12 · Arquivos: ✅ Dolphin com documentos de QA" title="12 · Arquivos"></a><br><sub>✅ Dolphin com documentos de QA</sub> |

| **13 · Terminal** | **14 · Kalk** | **15 · Tiling vertical** |
|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/plasma/13-terminal.png"><img src="assets/galeria-rodin-nativo/plasma/13-terminal.png" width="190" alt="13 · Terminal: ✅ Konsole com saída real e aviso de locale" title="13 · Terminal"></a><br><sub>✅ Konsole com saída real e aviso de locale</sub> | <a href="assets/galeria-rodin-nativo/plasma/14-calculator.png"><img src="assets/galeria-rodin-nativo/plasma/14-calculator.png" width="190" alt="14 · Kalk: ✅ Calculadora aberta" title="14 · Kalk"></a><br><sub>✅ Calculadora aberta</sub> | <a href="assets/galeria-rodin-nativo/plasma/15-top-bottom-tiling.png"><img src="assets/galeria-rodin-nativo/plasma/15-top-bottom-tiling.png" width="190" alt="15 · Tiling vertical: ✅ Dolphin em cima, Konsole embaixo; via KWin" title="15 · Tiling vertical"></a><br><sub>✅ Dolphin em cima, Konsole embaixo; via KWin</sub> |

**Pendente:** toque e digitação física, gesto de arraste, DSI, Mali/kbase e controles reais de áudio, sensores ou rede; também falta tema claro comprovado. O KWin não foi validado como compositor principal na DSI.

## Omarchy Mobile — 4 capturas nativas

**Rodin real, não QEMU.** Quickshell/QML da adaptação móvel iniciou em um **KWin virtual por software**, 450×1000; o Hyprland ainda não foi validado no aparelho. Estas quatro capturas contam como evidência parcial do shell nativo, não de um gerenciador Hyprland funcional. [Recibo](https://github.com/Deivisan/rodin-mobile-shell/blob/0a01af77de2d420a68f6b4c98453c4a049dbc6d4/research/omarchy-mobile.md).

| **01 · Home** | **02 · Gaveta** | **03 · Controles** | **04 · Espaços** |
|:---:|:---:|:---:|:---:|
| <a href="assets/galeria-rodin-nativo/omarchy/omarchy-home.png"><img src="assets/galeria-rodin-nativo/omarchy/omarchy-home.png" width="190" alt="01 · Home: ⚠️ Home sem cards; não comprova apps/gestos" title="01 · Home"></a><br><sub>⚠️ Home sem cards; não comprova apps/gestos</sub> | <a href="assets/galeria-rodin-nativo/omarchy/omarchy-drawer.png"><img src="assets/galeria-rodin-nativo/omarchy/omarchy-drawer.png" width="190" alt="02 · Gaveta: ✅ Renderizou por IPC; apps não executados" title="02 · Gaveta"></a><br><sub>✅ Renderizou por IPC; apps não executados</sub> | <a href="assets/galeria-rodin-nativo/omarchy/omarchy-shade.png"><img src="assets/galeria-rodin-nativo/omarchy/omarchy-shade.png" width="190" alt="03 · Controles: ✅ Shade aberto; controles reais não acionados" title="03 · Controles"></a><br><sub>✅ Shade aberto; controles reais não acionados</sub> | <a href="assets/galeria-rodin-nativo/omarchy/omarchy-spaces.png"><img src="assets/galeria-rodin-nativo/omarchy/omarchy-spaces.png" width="190" alt="04 · Espaços: ⚠️ Controle negativo; sem janelas Hyprland" title="04 · Espaços"></a><br><sub>⚠️ Controle negativo; sem janelas Hyprland</sub> |

**Pendente:** compositor Hyprland, abertura real de aplicações, tiling, gestos, áudio e rádio físicos, bloqueio, teclado, DSI e Mali. O ensaio QML encerrou a sua unidade sem sessão residual.

[Manifesto dos 53 PNGs nativos](assets/galeria-rodin-nativo/manifest.json) — cópias byte a byte, SHA-256, tema e contexto de cada ensaio. Atualizar esta seção com provas novas, mantendo este mesmo endereço.

---

## Arquivo · bancada anterior no PC (22 capturas, fora da meta nativa)

<details>
<summary>Ver 22 capturas anteriores — ARM64/QEMU no PC, sem prova física do telefone</summary>

22 capturas de tela reais do laboratório no PC, sem mockups nem imagens geradas. Miniaturas organizadas por interface, com os estados de teste e os respectivos recibos. **Clique numa imagem para abrir o PNG original.**

> [!IMPORTANT]
> Todas as imagens desta seção (22) vieram de **sessões Wayland virtuais de bancada no PC**, com userspace ARM64 em QEMU-user e sem o painel físico ou a Mali-G720 do telefone. São provas de inicialização, renderização ou interação daquela bancada; não significam que a interface já está instalada ou aprovada no Rodin.

| 📂 Grupo | PNGs únicos | O que as imagens demonstram neste ambiente |
|---|---:|---|
| [Plasma Mobile 6.8.4](#plasma-mobile--6-capturas) | **6** | Home, gaveta, launcher via IPC, OSK abre/fecha |
| [GNOME Mobile 51.2.mobile.27](#gnome-mobile--8-capturas) | **8** | Home, janela GTK, recentes, grade por gestos sintéticos, abertura do OSK e miniatura de Configurações |
| [Omarchy Mobile](#omarchy-mobile--4-capturas) | **4** | Home, apps e shade em KWin virtual; espaços vazios como controle negativo |
| [Emuladores](#emuladores--3-capturas) | **3** | RetroArch menu, ROM de teste do GBA, splash PPSSPP |
| [PSP · carga gráfica própria](#psp--1-captura) | **1** | Programa homebrew carregado e cena procedural renderizada no PPSSPP |
| **Total** | **22** | Hash dos PNGs e hash dos pixels decodificados distintos |

**Legenda:** ✅ passo demonstrado na bancada · 🟠 parcial/intermitente · ⚪ não testado ou controle negativo. Nenhum estado da tabela certifica o hardware físico.

---


## Plasma Mobile — 6 capturas

**Ambiente:** KWin/Plasma ARM64, Virtual-0 de 610×1356 a 60 Hz. Renderização por software. [Recibo completo](https://github.com/Deivisan/rodin-mobile-shell/blob/47524663e083ab2f502a2883d9a9540018e48733/docs/plasma-mobile-virtual-20261231.md).

| **01 · Home** | **02 · Gaveta** | **03 · Antes do launcher** |
| :---: | :---: | :---: |
| <a href="assets/galeria-20261231/plasma/home.png"><img src="assets/galeria-20261231/plasma/home.png" width="215" alt="01 · Home: ✅ Wallpaper, barra e navegação" title="01 · Home"></a><br><sub>✅ Wallpaper, barra e navegação</sub> | <a href="assets/galeria-20261231/plasma/drawer.png"><img src="assets/galeria-20261231/plasma/drawer.png" width="215" alt="02 · Gaveta: 🟠 Busca/categorias; lista de apps vazia" title="02 · Gaveta"></a><br><sub>🟠 Busca/categorias; lista de apps vazia</sub> | <a href="assets/galeria-20261231/plasma/qa-home2.png"><img src="assets/galeria-20261231/plasma/qa-home2.png" width="215" alt="03 · Antes do launcher: ✅ Controle antes do IPC" title="03 · Antes do launcher"></a><br><sub>✅ Controle antes do IPC</sub> |

| **04 · Launcher aberto** | **05 · Teclado aberto** | **06 · Teclado recolhido** |
| :---: | :---: | :---: |
| <a href="assets/galeria-20261231/plasma/qa-launcher2.png"><img src="assets/galeria-20261231/plasma/qa-launcher2.png" width="215" alt="04 · Launcher aberto: ✅ Efeito visual do D-Bus" title="04 · Launcher aberto"></a><br><sub>✅ Efeito visual do D-Bus</sub> | <a href="assets/galeria-20261231/plasma/osk-visible.png"><img src="assets/galeria-20261231/plasma/osk-visible.png" width="215" alt="05 · Teclado aberto: ✅ Janela Qt e QWERTY US" title="05 · Teclado aberto"></a><br><sub>✅ Janela Qt e QWERTY US</sub> | <a href="assets/galeria-20261231/plasma/osk-hidden.png"><img src="assets/galeria-20261231/plasma/osk-hidden.png" width="215" alt="06 · Teclado recolhido: ✅ Retorno ao campo sem sobreposição" title="06 · Teclado recolhido"></a><br><sub>✅ Retorno ao campo sem sobreposição</sub> |

**Pendente:** gestos por toque não tiveram efeito na fixture; digitação, ABNT2, recentes, DSI física e aceleração Mali/kbase não estão validados.

## GNOME Mobile — 8 capturas

**Ambiente:** GNOME Shell/Mutter Mobile ARM64, Meta-0 de 450×1000 a 60 Hz, Mesa software. [Recibo completo](https://github.com/Deivisan/rodin-mobile-shell/blob/34de2c6cc475cf4a62f07a5c64b71df76d814057/docs/gnome-mobile-51-monitor-virtual.md).

| **01 · Home** | **02 · Janela GTK** | **03 · Recentes** | **04 · Grade de apps** |
| :---: | :---: | :---: | :---: |
| <a href="assets/galeria-20261231/gnome/home.png"><img src="assets/galeria-20261231/gnome/home.png" width="190" alt="01 · Home: ✅ Layout móvel; aviso sem GDM" title="01 · Home"></a><br><sub>✅ Layout móvel; aviso sem GDM</sub> | <a href="assets/galeria-20261231/gnome/gtk-portrait.png"><img src="assets/galeria-20261231/gnome/gtk-portrait.png" width="190" alt="02 · Janela GTK: ✅ Aplicativo Wayland em retrato" title="02 · Janela GTK"></a><br><sub>✅ Aplicativo Wayland em retrato</sub> | <a href="assets/galeria-20261231/gnome/recents.png"><img src="assets/galeria-20261231/gnome/recents.png" width="190" alt="03 · Recentes: ✅ Visão geral por gesto sintético" title="03 · Recentes"></a><br><sub>✅ Visão geral por gesto sintético</sub> | <a href="assets/galeria-20261231/gnome/app-grid.png"><img src="assets/galeria-20261231/gnome/app-grid.png" width="190" alt="04 · Grade de apps: ✅ Segundo gesto; ícones da fixture" title="04 · Grade de apps"></a><br><sub>✅ Segundo gesto; ícones da fixture</sub> |

| **05 · Teclado no app** | **06 · Acentos** | **07 · Teclado na busca** | **08 · Configurações** |
| :---: | :---: | :---: | :---: |
| <a href="assets/galeria-20261231/gnome/gtk-osk.png"><img src="assets/galeria-20261231/gnome/gtk-osk.png" width="190" alt="05 · Teclado no app: ✅ Abre com o campo focado" title="05 · Teclado no app"></a><br><sub>✅ Abre com o campo focado</sub> | <a href="assets/galeria-20261231/gnome/gtk-osk-accents.png"><img src="assets/galeria-20261231/gnome/gtk-osk-accents.png" width="190" alt="06 · Acentos: 🟠 Seletor aberto; letra não inserida" title="06 · Acentos"></a><br><sub>🟠 Seletor aberto; letra não inserida</sub> | <a href="assets/galeria-20261231/gnome/overview-osk-search.png"><img src="assets/galeria-20261231/gnome/overview-osk-search.png" width="190" alt="07 · Teclado na busca: ✅ OSK na visão geral" title="07 · Teclado na busca"></a><br><sub>✅ OSK na visão geral</sub> | <a href="assets/galeria-20261231/gnome/settings-thumbnail.png"><img src="assets/galeria-20261231/gnome/settings-thumbnail.png" width="190" alt="08 · Configurações: 🟠 Miniatura, não painel em primeiro plano" title="08 · Configurações"></a><br><sub>🟠 Miniatura, não painel em primeiro plano</sub> |

**Pendente:** digitação confirmada, lockscreen real, Configurações em primeiro plano, painel rápido, toque/DSI físicos, GPU e serviços do Rodin.

## Omarchy Mobile — 4 capturas

**Ambiente:** QML/Quickshell da adaptação Cube-Oakley em KWin virtual, 610×1356. O **Hyprland não iniciou nessa bancada**; os quadros não são prova de uma sessão Hyprland. [Recibo completo](https://github.com/Deivisan/rodin-mobile-shell/blob/cffb6a9c6cd7c944ed74a5ca8d57c2b3bec4f384/research/omarchy-mobile.md).

| **01 · Tela inicial** | **02 · Apps** | **03 · Painel rápido** | **04 · Espaços** |
| :---: | :---: | :---: | :---: |
| <a href="assets/galeria-20261231/omarchy/omarchy-home.png"><img src="assets/galeria-20261231/omarchy/omarchy-home.png" width="190" alt="01 · Tela inicial: ✅ Home mínimo renderizou" title="01 · Tela inicial"></a><br><sub>✅ Home mínimo renderizou</sub> | <a href="assets/galeria-20261231/omarchy/omarchy-apps.png"><img src="assets/galeria-20261231/omarchy/omarchy-apps.png" width="190" alt="02 · Apps: ✅ Gaveta aberta por IPC" title="02 · Apps"></a><br><sub>✅ Gaveta aberta por IPC</sub> | <a href="assets/galeria-20261231/omarchy/omarchy-shade.png"><img src="assets/galeria-20261231/omarchy/omarchy-shade.png" width="190" alt="03 · Painel rápido: ✅ Shade visível; controles HW não provados" title="03 · Painel rápido"></a><br><sub>✅ Shade visível; controles HW não provados</sub> | <a href="assets/galeria-20261231/omarchy/omarchy-spaces.png"><img src="assets/galeria-20261231/omarchy/omarchy-spaces.png" width="190" alt="04 · Espaços: ⚪ Controle negativo, sem janelas Hyprland" title="04 · Espaços"></a><br><sub>⚪ Controle negativo, sem janelas Hyprland</sub> |

**Pendente:** inicialização Hyprland com a pilha gráfica correta, janelas e gestos físicos, DSI, Mali, teclado e integração dos serviços reais. Os controles visíveis no shade não confirmam o hardware correspondente.

## Emuladores — 3 capturas

**Ambiente:** ALARM AArch64 no PC, Sway headless 960×540, renderização Mesa software. [Recibo completo](https://github.com/Deivisan/rodin-mobile-shell/blob/30fdc164272b828f0553531f8e11fe764d0b2e4f/docs/emulacao-rodin-2026-12-31.md).

| **01 · RetroArch** | **02 · mGBA / GBA** | **03 · PPSSPP** |
| :---: | :---: | :---: |
| <a href="assets/galeria-20261231/emulacao/retroarch-menu.png"><img src="assets/galeria-20261231/emulacao/retroarch-menu.png" width="240" alt="01 · RetroArch: 🟠 Menu abriu; outros arranques falharam" title="01 · RetroArch"></a><br><sub>🟠 Menu abriu; outros arranques falharam</sub> | <a href="assets/galeria-20261231/emulacao/mgba-canario.png"><img src="assets/galeria-20261231/emulacao/mgba-canario.png" width="240" alt="02 · mGBA / GBA: ✅ ROM de teste própria; três faixas por pixels" title="02 · mGBA / GBA"></a><br><sub>✅ ROM de teste própria; três faixas por pixels</sub> | <a href="assets/galeria-20261231/emulacao/ppsspp-splash.png"><img src="assets/galeria-20261231/emulacao/ppsspp-splash.png" width="240" alt="03 · PPSSPP: ✅ Splash OpenGL; não é o menu nem um jogo" title="03 · PPSSPP"></a><br><sub>✅ Splash OpenGL; não é o menu nem um jogo</sub> |

**Pendente:** estabilidade do RetroArch, Snes9x, latência/FPS de jogos, Vulkan, controles e áudio físicos. Sem estimativa do desempenho nativo baseada em QEMU.

## PSP — 1 captura

**Ambiente:** PPSSPP 1.20.4-4 ARM64, SDL Wayland no Sway headless 960×540, Mesa OpenGL software. A carga é a ROM homebrew **PSP GE v1** própria. [Recibo completo e projeto de benchmark](https://github.com/Deivisan/Rodin-Benchmarks/blob/274b49357e01733f04d888426bea9e7f255d226c/gaming/evidence/psp-ge-pc-wayland.md).

| ✅ Frame procedural após boot da carga | O que demonstra |
|:---:|:---|
| <a href="assets/galeria-20261231/psp/psp-ge-pc-wayland.png"><img src="assets/galeria-20261231/psp/psp-ge-pc-wayland.png" width="260" alt="Cena procedural colorida da carga homebrew PSP GE v1 em OpenGL software" title="PSP GE v1 · frame real"></a> | **Programa de PSP realmente executado** no emulador e cena gráfica renderizada. Não é tela inicial, vídeo externo ou imagem gerada. O log registra o boot do EBOOT. Ainda não mede FPS, Mali, consumo, áudio, toque ou estabilidade no telefone. |


---

## Interfaces sem capturas adicionais nesse lote do PC

Umbriel + Noctalia, Phosh e Sailfish não possuem novos PNGs nesses cinco recibos pinados. Isso não apaga os trabalhos anteriores nem declara que esses shells não funcionam; simplesmente não há imagem nova deste lote para colocar na galeria. Waydroid foi avaliado separadamente, sem imagem correspondente neste conjunto.

## Rastreabilidade do laboratório no PC

[Manifesto dos 22 PNGs](assets/galeria-20261231/manifest.json) com repositório, commit, caminho original, dimensão e SHA-256 de cada arquivo. As imagens são cópias byte a byte dos cinco snapshots de origem. Sem corte, retoque, remix ou captura do desktop pessoal do usuário. Todas foram verificadas como PNGs válidos; a comparação de SHA-256 e de conteúdo de pixels RGBA não encontrou duplicatas exatas. Quadros parecidos de sessões diferentes foram mantidos porque representam etapas distintas do teste.

</details>
