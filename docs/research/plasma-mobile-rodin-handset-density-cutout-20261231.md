# Rodin: densidade, escala e cutout no Plasma Mobile 6.8.4

**Estado:** proposta de perfil pela fonte oficial + overlay Android versionado, teste de geometria offline. Nenhuma mudança de escala ou outro acesso ao telefone nesta auditoria. Não confundir DSI fullscreen do KWin aninhado com saída DRM nativa.

## 1. A unidade certa

Rodin .166 usa DSI 1220×2712. O inventário existente deriva ~445,8 ppi e 17,55 px/mm (diagonal nominal 6,67”). **490/500 dpi Android são densidades lógicas de interface, não os ppi físicos.** Android define dp usando dpi lógico/160; [documentação Android](https://developer.android.com/training/multiscreen/screendensities?hl=pt-br) e [DisplayMetrics](https://developer.android.com/reference/android/util/DisplayMetrics) distinguem densidade lógica da medição física. 500/160=3,125; 490/160=3,0625. A preferência Android de texto em sp ainda é outra variável.

Qt e KWin usam coordenadas independentes e DPR pela saída; [Qt 6.12 High DPI](https://doc.qt.io/qt-6.12/highdpi.html) e [unidades Plasma/Kirigami](https://develop.kde.org/docs/plasma/widget/plasma-qml-api/) não definem uma equivalência dp→unidade Kirigami. Fontes dependem de tamanho em pontos e métricas lógicas, ícones/espaçamento do tema. `QT_SCALE_FACTOR` multiplica DPR nativo; forçar DPI de fonte e escala da saída ao mesmo tempo pode inflar texto e quebrar layouts. [KDE guia de fontes](https://docs.kde.org/stable_kf6/pt_BR/plasma-workspace/kcontrol/fonts/index.html) trata DPI de fonte separado, com contexto histórico X11. Não usar como substituto da escala Wayland.

| Escala | Área lógica calculada (aprox.) | 48 unidades lógicas físicas | Tamanho físico aproximado | Uso |
|---|---:|---:|---:|---|
| 1,5 atual | 813,3×1808 | 72px | 4,1 mm | Perfil demonstra mais UI tipo desktop; alvos podem ficar pequenos. |
| 2,5 | 488×1084,8 | 120px | 6,8 mm | Controle intermediário, mais espaço útil para apps não responsivos. |
| 3,0 | 406,7×904 | 144px | 8,2 mm | **Primeira escolha de comparação**: próximo da densidade Android e bom intervalo de ajuste. |
| 3,125 | 390,4×867,8 | 150px | 8,5 mm | Comparador solicitado para Android 500dpi, não obrigação de copiar o tema. |
| Android 490dpi | 398,4×885,6 dp | 147px/48dp | 8,4 mm | Densidade lógica declarada no tree Android de referência; 3,0625 não precisa virar escala KDE. |

A referência Android de 48dp fornece um alvo físico concreto (150px à densidade500); não impor que cada unidade Kirigami seja um dp. Conferir botões **clicáveis** e não só tamanhos de glyph. Medir também label legível, OSK, campos de senha, apps Qt/GTK, tamanho mínimo de janela, ação do painel e texto em português sem cortes.

### Escolha de escala no KWin aninhado — cuidado com dupla escala

Em KWin 6.8.4 [main_wayland](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/main_wayland.cpp#L551-L558) lê `--scale`, e [WaylandBackend::createOutputs](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/backends/wayland/wayland_backend.cpp#L477-L490) multiplica tamanho inicial pela escala. **Mas** [WaylandOutput::applyConfigure](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/backends/wayland/wayland_output.cpp#L466-L478) atualiza modo e escala pelo tamanho reportado pelo compositor pai e `preferred_scale/120`. Em fullscreen, o Umbriel controla a escala efetiva; passar `--width 390 --height 868 --scale 3.125` isoladamente não garante esse viewport final.

O dono do lease deve coordenar perfis temporários de escala da DSI do pai (com rollback) ou validar em saída virtual isolada que anuncie escala/geometry corretas. Não usar `QT_SCALE_FACTOR`, `QT_SCREEN_SCALE_FACTORS` ou forçar DPI junto; fixar font scale padrão na primeira comparação. Confirmar em cada sessão a área lógica efetiva, DPR Qt, tamanho do buffer/screenshot e `preferred_scale`. 2,5, 3,0 e 3,125 cabem exatamente em múltiplos de 1/120 (300, 360, 375); o arredondamento de dimensões/última linha deve ser observado.

## 2. Medidas do cutout e bordas — fontes concretas

A [árvore Android Rodin 16.2](https://github.com/xiaomi-mt6899-dev/android_device_xiaomi_rodin/tree/2b3ffd8c4f904efdaeea861fde96d71103343b38), coincidindo com 1220×2712 em [device.mk](https://github.com/xiaomi-mt6899-dev/android_device_xiaomi_rodin/blob/2b3ffd8c4f904efdaeea861fde96d71103343b38/device.mk#L31-L32) e densidade490 em [BoardConfig.mk](https://github.com/xiaomi-mt6899-dev/android_device_xiaomi_rodin/blob/2b3ffd8c4f904efdaeea861fde96d71103343b38/BoardConfig.mk#L43), fornece:

- [FrameworksResOverlay/config.xml](https://github.com/xiaomi-mt6899-dev/android_device_xiaomi_rodin/blob/2b3ffd8c4f904efdaeea861fde96d71103343b38/overlay/FrameworksResOverlay/res/values/config.xml#L408-L432): caminho retangular conservador top-center x=-39..39, y=0..102, em pixels na orientação natural. Em painel 1220, o envelope semiaberto é **x 571..649, y 0..102 (78×102 px)**. Este é o recorte reservado pelo overlay, não medição do diâmetro físico literal da câmera.
- [FrameworksResOverlay/dimens.xml](https://github.com/xiaomi-mt6899-dev/android_device_xiaomi_rodin/blob/2b3ffd8c4f904efdaeea861fde96d71103343b38/overlay/FrameworksResOverlay/res/values/dimens.xml#L9-L28): radius superior/inferior 106px, statusbar 102px portrait e 24dp landscape.
- [SystemUIResOverlay](https://github.com/xiaomi-mt6899-dev/android_device_xiaomi_rodin/blob/2b3ffd8c4f904efdaeea861fde96d71103343b38/overlay/SystemUIResOverlay/res/values/config.xml#L41-L55): rounded-corner content padding=56px, padding superior=14px, bordas statusbar=3px. Paddings da árvore Android não devem ser automaticamente somados aos da KDE; usar 56px como envelope inicial conservador de conteúdo, não afirmar que é a margem visual final do Plasma.
- Corrobora [inventário do projeto](../../visual-qa/RODIN-HARDWARE-PUZZLE.md#22-features-físicas--lógicas-derivado). O tree [crDroid 17](https://github.com/crdroidandroid/android_device_xiaomi_rodin/tree/24bd820ed9bd839a6c722eaa0ab513071b1a0ddb) tem target de dimensões 1280×2772, densidade480 e path 66×115. Não aplicar automaticamente a um modo 1220×2712. Não foi identificado nesta rodada um Xiaomi Parts Nescau explicitamente pinado com geometria superior a essa fonte de overlay; não inventar dados do hardware.

## 3. O Plasma já fornece um formato de preset de dispositivo

A [documentação oficial do preset v6.8.4](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/devices/README.md) e [spec.conf](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/devices/spec.conf) definem altura de painel, centro reservado (notch), margens e orientações em **pixels físicos**. Exemplos Fairphone5/6 já usam `centerSpacing`. [DevicePresets](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/envmanager/devicepresets.cpp#L27-L86) detecta DT ou configuração explícita; [PanelSettingsDBusObject](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/components/mobileshellstate/panelsettingsdbusobjectmanager.cpp#L145-L162) divide valores por escala e recalcula quando muda rotação/escala. [Constants.qml](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/components/mobileshell/qml/components/Constants.qml) usa statusBarHeight para espessura da barra.

[Candidato de preset](../../configs/plasma-mobile-device-presets/xiaomi,rodin.conf) contém o envelope físico. Na próxima janela autorizada, montar **somente dentro do namespace privado** como `/usr/share/plasma-mobile-device-presets/xiaomi,rodin.conf`, selecionar `[Device] device=xiaomi,rodin` no seu plasmamobilerc isolado, executar envmanager antes do shell. Nunca confundir com o config global do Umbriel. Consultar a propriedade de painel por tela no bus privado (`/Mobile/Panels/<nome sem hifens>`), verificar efetivo preset, proteção e zona de reserva.

| Escala | Status H=102 px em lógico | Centro=78 px em lógico | Padding=56 px em lógico |
|---:|---:|---:|---:|
| 2,5 | 40,8 (arredondar outward para ≥41 se necessário) | 31,2 | 22,4 |
| 3,0 | 34 | 26 | 18,67 |
| 3,125 | 32,64 (≥33 se inteiro) | 24,96 | 17,92 |

**Bloqueio de centro identificado no código:** apesar de `statusBarCenterSpacing` chegar ao D-Bus, [StatusBar.qml v6.8.4](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/components/mobileshell/qml/statusbar/StatusBar.qml#L75-L156) usa um espaçador flexível entre relógio e indicadores, não consome esta propriedade. O preset corrige altura e margens, mas não garante sozinho a faixa central fixa. Se a inspeção de geometria detectar sobreposição, ajustar QML isolado com grupos ancorados em metades, faixa de exclusão central de pelo menos 78px físicos (margem extra escolhida visualmente), limitar overflow de indicadores secundários e preservar estado de rede/bateria. O layout principal não deve cruzar o furo em 390 unidades lógicas. Não usar apenas espaçador que desliza conforme textos. A QML atual também troca left/right em padding; valores simétricos deixam isso irrelevante, mas corrigir se algum preset assimétrico for usado.

### Orientação e apps

Retângulo natural 571..649,0..102 em landscape clockwise vira x=2610..2712,y=571..649; counterclockwise x=0..102,y=571..649. Invertido, x=571..649,y=2610..2712. O preset mapeia painel/navegação pelos lados naturais; **não** constitui API de safe area para todos os apps. Ao virar 180°, navigationPanelHeight=102 na borda natural Top é sugestão para modo botões; Constants.qml ignora override da navegação no modo gesture e usa espessura padrão. Landscape, apps fullscreen e notch lateral exigem prova específica ou reserva da faixa, sem consumir permanentemente tela em landscape se não houver conflito. KWin 6.8.4 tem [regra de auto-movimento lateral desativada](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/components/mobileshell/qml/components/Constants.qml) por problemas de teclado e crash. Portanto não habilitar por conveniência. Docked mode é perfil separado; respeitar gestos e apps com janelas redimensionáveis.

## 4. Gate visual útil, sem repetir testes caros

1. Reusar a sessão de KWin GLES Mali já comprovada e o renderer do plasmashell; documentar snapshot de escala/DPR/viewport, status area e touch target. Primeiro 2,5, depois 3,0 e 3,125 se houver necessidade. Escolher o de melhor equilíbrio, não maximizar escala à cegas.
2. Aplicar preset no runtime isolado e checar altura/paddings/spacing recebidos; foto/observação visual física em notch além de screenshot (captura digital não mostra o furo). Barra reserva área até y≥102px, nenhuma etiqueta/interação sobre cutout/cantos, relógio e indicadores com espaço.
3. Mesmas telas em cada escala: Home, recents, quick settings parcial/total, apps Settings/Dolphin/Firefox, teclado/lock quando autorizado, portrait/landscape e docked. Verificar textos pt-BR legíveis, hit target de referência ~8–9mm onde possível e sem controls escondidos ou layout desktop forçado. Medir frame time/CPU, não confundir ajuste visual com desempenho.
4. Se a barra não caber na largura de 390, manter escala preferida e reduzir itens secundários, usar layout responsivo e fonte adequada. Não adicionar escala de fonte global para corrigir um componente.
5. Confirmar que apps não colocam ações em cima da câmera em fullscreen/rotação e que a área protegida não consome espaço quando não existe cutout naquela borda. Só depois propor persistência e rollback simples.

[Fixture geométrica](../../tests/handset/rodin-panel-geometry.py) valida apenas envelope, conversão de escalas e rotações; não é render, touch ou prova física. Todas as validações permanecem para o worker dono do lease.
