# Glacier-Rodin · Nemo Mobile

**Shell adicional do Rodin, distinto do Sailfish OS.** Glacier é a Home aberta do [Nemo Mobile](https://nemomobile.net/glacier-home/). O código de [Glacier Home 2.1](https://github.com/nemomobile-ux/glacier-home/tree/d155aeaefae6724adc5818a5560adfaf3af5b6fe) usa **Qt 6, Lipstick Qt6 e Nemo.Controls**. Ele não abre a Home oficial da Jolla nem fornece o Android AppSupport. Não misture este runtime com o Sailfish Qt5.

## O que esta variante modifica

- O painel interno do POCO é identificado por `xiaomi,rodin` no device tree **e** pelo nome DSI explicitamente selecionado em `GLACIER_RODIN_INTERNAL_OUTPUT`. Um monitor externo ou virtual não herda o recorte por ter o mesmo tamanho. O nome sozinho não substitui a identificação física da saída.
- Em **retrato normal**, o [envelope nativo](https://github.com/Deivisan/rodin-mobile-shell/blob/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin/panel-profile.json) é convertido para a largura e a altura lógicas **uma vez**, arredondando para fora. Para 390×868 dá uma faixa de **33 unidades de altura** e intervalo horizontal **[182,208)**. Relógio e indicadores ficam em lados separados da faixa central. O gesto de abrir o painel é rejeitado dentro do recorte, não nas laterais. A Home, o painel de apps e a camada do compositor usam a mesma fórmula de altura; superfícies genuinamente fullscreen conservam a política do upstream.
- O patch preserva a UI e aparência do Glacier; não adiciona desenho Android falso. Ângulos indefinidos, retrato invertido, paisagem e formatos incompatíveis preservam o comportamento original: **safe-area em paisagem permanece pendente**. Quando a área fica apertada, os grupos se limitam aos seus lados (ícones de menor prioridade podem ficar cortados); ainda não há política de overflow nem aprovação visual.
- Só se prepara o **userspace**: sem flash, driver, mudança de Mesa, ConnMan no host ou alteração do BlueZ. O upstream tem backend de ConnMan, MCE e integração de classe Bluetooth; rodar o binário com o D-Bus de sistema do Arch e `/tmp` do host compartilhados seria uma prova inválida. Usar namespace com `/tmp` e barramentos privados; acesso aos serviços do Rodin só por leitura específica e depois da respectiva integração.

## Evidência e reprodução

| Prova | Resultado |
|---|---|
| Fonte e binário upstream | Tag 2.1 / commit `d155aeaefae6724adc5818a5560adfaf3af5b6fe`; a release OBS compila para AArch64. Os três arquivos QML-alvo no RPM oficial são byte a byte iguais à tag. |
| Procedência | Chave da [API do projeto OBS](https://api.opensuse.org/public/source/devel:NemoMobile/_pubkey) com fingerprint `98F6048B3769B3BF5D746F141BCCAE7626E28283`, mesmo fingerprint na distribuição. Assinatura do índice via GPG, SHA-512 do primary e dos quatro RPMs e assinaturas individuais RPM verificadas em keyring temporário. [Lista e hashes](evidence/upstream-lock.json), [repomd](evidence/repomd.xml), [assinatura](evidence/repomd.xml.asc). Isso é verificação de proveniência, não teste do telefone. |
| Componentes abertos verificados (não instalados no host) | `lipstick-glacier-home 2.1-1.2`, `glacier-settings 0.11.4-1.1`, `lipstick-qt6 1.8.0-1.1`, `qtquickcontrols-nemo 6.7.7-1.1`, todos AArch64. O ELF do compositor depende de `liblipstick-qt6.so.1.1`, Qt6Quick, Qt6WaylandCompositor etc. Não há garantia de compatibilidade entre estes RPMs do Tumbleweed e a base do Arch. |
| Geometria | QtTest real, em bancada Qt 6.12.1 x86: três grupos de casos afirmativos/negativos, cinco resultados com init/cleanup, sem falha. Testa projeção em escalas fracionárias, bordas inclusive/exclusiva e não aplicação a saídas externas. **Não** é captura da DSI. |
| Build da variante inteira | [CI AArch64](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52924736548), upstream congelado, imagem Tumbleweed ARM64 por digest. O job gera `glacier-rodin-2.1-aarch64` (binário e recursos da variante para um runtime separado). O GitHub registra `completed/success` para o commit `f2844c1`. É o build **anterior** ao patch de cartões; não comprova este incremento nem um boot. |
| Teste no POCO | **NOT_TESTED** para esse shell. Sem prova de composição acelerada, toque, aplicativos reais, gestos, painel físico ou redes e travamento pelo backend do Rodin. Nada aqui vale como captura do Sailfish ou como prova de Android. |

Para reproduzir a parte geométrica: aplicar `glacier-2.1-rodin-panel.patch` sobre o commit exato, copiar `src/qml/RodinPanel.js` e `qa/tst_rodin.qml` para a mesma pasta temporária e executar `QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software qmltestrunner -input PASTA`. O build pesado fica no CI. A [adaptação de upstream](https://nemomobile.net/pages/nemomobile-2025-june-to-december/) aponta o projeto OBS do Nemo, não o runtime fechado da Jolla.

**Próxima prova física:** primeiro sessão Wayland privada no Rodin real e locale pt_BR (a tradução upstream existe, precisa medir cobertura); abrir Home e Settings e retornar por gesto; depois DSI, capturar relógio e shade respeitando a câmera, teclado e janelas de dois apps. Validar bateria e rede contra o host antes de expor indicadores. Remover apenas a camada privada para reverter.

## Cartões de janelas · incremento de 31/12

O Glacier já tinha carrossel horizontal, toque para trazer uma janela à frente e gesto para dispensá-la. Não era necessário recriar uma Home. O defeito estava no delegado: em 90° trocava largura e altura **antes** de girar novamente; o botão de fechar e o ícone eram filhos dessa textura escalada, e o gesto media a distância no próprio elemento que se movia. Em uma janela de vídeo horizontal isso podia cortar a prévia e girar/encolher o alvo.

O segundo patch troca a moldura do delegado Qt6 real: preserva as dimensões do cliente, gira a superfície uma vez e calcula o retângulo clicável a partir dela. Título, ícone e fechar ficam em uma faixa fixa, usando as cores do tema. O botão mede `Theme.dp(48)` e aceita toque, Espaço, Enter e ação de acessibilidade; em pt-BR há “Fechar %1”, “Fechar todos” e “Aplicativo”. O swipe usa coordenadas da cena, não do cartão arrastado. Um fechamento atrasado não é enviado a uma janela que tomou o lugar da anterior no modelo. A adaptação vale também para saídas externas do *fork*, sem aplicar o recorte da câmera a elas.

**Não há capa fictícia.** O conteúdo continua vindo de `WindowPixmapItem` do Lipstick e só existe se a sessão publicar uma janela. A [organização do Lipstick](https://docs.sailfishos.org/Reference/Core_Areas_and_APIs/Apps_and_MW/Lipstick/) e os [gestos do Sailfish](https://docs.sailfishos.org/Develop/Apps/UI/) inspiram janelas reais, não uma cópia da Home da Jolla. [Android AppSupport](https://docs.sailfishos.org/Reference/Android_Compatibility/) não é parte deste pacote. No [checkpoint Waydroid](https://github.com/Deivisan/rodin-mobile-shell/commit/8264719) havia Binder/LXC/init, **não um app visível**. Sem lançar um APK e observar sua superfície no compositor, não vender como integração.

**Provas deste incremento:** Qt 6.12.1 / x86_64 / offscreen / software. O teste com o QML distribuído (`SwitcherItem` e moldura), tema e cliente substitutos passou **6/6**, incluindo 30 combinações de tamanho e rotação, pixel renderizado, toque, teclado, swipe, cancelamento de movimento curto e reatribuição de linha. Também passaram os grupos QtTest do próprio upstream `app_switcher` (10 resultados), `switcher_empty_tap` (5) e `switcher_close_all` (3), **incluindo init e cleanup**, com mocks de compositor/estilo; o grupo de toque foi atualizado para localizar a nova posição do botão. O catálogo pt_BR compilou com lrelease. Não houve novo build binário AArch64 nem teste físico deste patch.

**Reproduzir** a partir deste checkout e de uma cópia limpa do Glacier 2.1 (não no aparelho):
```sh
P="$PWD/packaging/glacier-rodin"
G=/caminho/glacier-home
test "$(git -C "$G" rev-parse HEAD)" = d155aeaefae6724adc5818a5560adfaf3af5b6fe || exit 1
for patch in "$P/glacier-2.1-rodin-panel.patch" "$P/glacier-2.1-rodin-cards.patch"; do
    git -C "$G" apply --check "$patch" && git -C "$G" apply "$patch" || exit 1
done
# Em ambiente privado com PySide6-Essentials:
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software python "$P/qa/test-overview.py" "$G" -v
```

**Próximo aceite:** dentro da sessão nativa isolada, abrir duas janelas reais (navegador e VLC), alternar por gesto, girar a janela de vídeo, fechar só a selecionada e confirmar que a outra continua viva. Confirmar tamanho físico do toque, leitura do título e ausência de prévias ao bloquear. Depois, se Waydroid entregar a primeira janela Android, repetir com ela. Uma janela que não apareceu não conta como capa ou app funcional.

## Integração dos deltas independentes · 31/12

Os três pais de integração são os commits já revisados no GitHub, não cópias/cherry-picks:

| PR | Commit | Resultado na árvore conjunta |
|---|---|---|
| [#68](https://github.com/Deivisan/rodin-mobile-shell/pull/68) | `fe6299c58f6d15cbe4c0113dd5bd7e90f4f645b2` | Cartões/gestos: 6/6; upstream app_switcher 10/10, empty_tap 5/5, close_all 3/3 (incl. init/cleanup). |
| [#79](https://github.com/Deivisan/rodin-mobile-shell/pull/79) | `ac3b7b9aa5a59e07ca2076ea61e1575b909a688c` | Lançadores reais: 7/7 no modelo C++ Qt6/GIO. [Procedimento](launcher/README.md). |
| [#91](https://github.com/Deivisan/rodin-mobile-shell/pull/91) | `4a224e28c20f9f9dfda92396fc7548072cca2e9e` | Host readonly: 7/7 no receptor C++ + 1/1 no QML Statusbar. [Procedimento](host-status/README.md). |

Painel/cutout: 5/5 QtTest (incl. init/cleanup). O catálogo pt_BR compilou (57 traduções geradas, 8 ainda não finalizadas, outras 20 ausentes). Ambos os binários de teste C++ foram recompilados a partir do **mesmo upstream com os quatro patches** (host-status → painel → cartões → launcher). Qt6.8.2 nativo x86_64 e Qt6.12.1 software/offscreen; nenhum resultado é teste físico ou build completo AArch64 deste head.

### Um gate físico, uma sessão de aceite

1. Após revisão do conjunto e janela de build ARM64, verificar ELF e manifesto dos arquivos e preparar um runtime **isolado**, incluindo o exportador host-readonly da mesma coorte. Não selecionar renderer diferente no Arch nem instalar serviços/Mesa/blobs na base. Conferir que o catálogo Qt6/Lipstick/Nemo é coerente. O build histórico de f2844c1 não basta.
2. Subir em saída Wayland privada no aparelho. Verificar compositor/renderer efetivos, identidade, tamanho lógico/escala, Wayland socket dos clientes, locale pt_BR e existência dos seis IDs. Abrir somente os disponíveis (pelo menos navegador e VLC), recolher screenshots reais e confirmar retorno ao aplicativo. Verificar SHA do pacote, sem alegar sucesso com captura virtual do PC.
3. Na DSI reconhecida, testar recorte, leitura/toque, alternador de 2+ apps, rotação e gesto de fechamento; o aplicativo que ficou deve continuar vivo. Confirmar que o modo lock realmente autentica e oculta as prévias (não confundir tela de lock fake). Comparar percentuais do BMS e associação real no contrato com a barra; ausente deve ocultar, não desenhar zero. Comprovar renderer, toque e ausência de buffers degradados.
4. O Android só entra no aceite se houver janela de um APK aberta dentro da sessão. Binder/LXC/init ou serviço RUNNING não bastam. Shade, teclado/locale geral, rádio, áudio, câmera e suspensão permanecem frentes separadas. Guardar recibo com cada PASS/FAIL/NOT_TESTED. Retirar só a camada privada para rollback.

Este gate exige janela de acesso físico autorizada e sessão que preserve o Umbriel instalado. Sem imagens da DSI e duas superfícies reais, o port permanece **OFFLINE_VERIFIED / HW_NOT_TESTED**.

### Perfil de interface Rodin unificado (regressão pós-integração)
O contrato 4d75332 permite Device Tree `mediatek,MT6899\0` e marcador
`rodin-arch-root94-populated-2026-12-25`, sem `xiaomi,rodin`. O launcher antes
caía no Home Nemo genérico e gravava quatro atalhos inexistentes embora o
status já escolhesse Rodin. Corrigido pelo patch final de perfil compartilhado:
DT específico Rodin, ou MT6899 **e** marcador exato; leitura limitada no
sysfs canônico, fallback /proc/device-tree; override de UI `=0` ou `=1`
continua independente por frontend. Isso não autoriza telemetria/hardware:
o exporter continua verificando o root/coorte/boot. Não migra Home salvo
anteriormente, nem com override alterado.

QA adicional: compilar o modelo real após cinco patches, executar
`RODIN_REQUIRE_BWRAP=1 launcher/qa/run.sh <fonte>` com Bubblewrap capaz de
criar namespace privado. 11/11 casos do Home, inclusive quatro novos
fixtures de identidade (DT real no caminho sysfs e marcador no /etc
privado, negativo MT6897, SoC sem marcador, override=0 + não migração).
7/7 regressões do leitor nativo de status passaram. Nenhum dispositivo
ou novo compositor ARM64 executado.

### Fechamento por janela e timeout (Lipstick 1.8.0)
O closeClientForWindowId() do [Lipstick 1.8.0, fcaf60b](https://github.com/nemomobile-ux/lipstick/tree/fcaf60bf746854986d9dac29986620137dd2159f)
faz sendClose() para XDG toplevel, **mas** pode pedir quit a todo o
cliente ou encerrar sua conexão em fallback. O card antigo emitia
dismissed e sumia mesmo quando a janela permanecia viva. O patch final
usa o método público/exportado LipstickCompositorWindow::topLevel()
do pino 1.8.0 e seu QWaylandXdgToplevel::sendClose() exclusivamente.
O C++ revalida a identidade do objeto e ID e mantém a filtragem
de windows reais; popups/non-XDG/in-process ficam indisponíveis.
Não há fallback client-wide, signal de kill ou promessa de fechamento
confirmado. Swipe/botão e teclado passam pela mesma ação. Enquanto a
solicitação está pendente, o card permanece visível em estado reduzido;
recusa/timeout (900 ms após envio) restaura sua ação. A remoção real
continua sob o modelo de janelas. Close All usa snapshot de objetos,
não IDs de linha mutáveis, e só envia requisições a XDG toplevels.

QA: 9/9 Qt 6.12.1 real offscreen nos dois QML escritos para Rodin
(30 combinações de rotação/tamanho, toque, teclado, horizontal,
reciclagem, recusa, timeout, duas superfícies do mesmo cliente).
Compositor/teste de fechamento são doubles; a API nativa foi conferida
no source exato 1.8.0, não recompilada em ARM64 nesta rodada.
Teste físico único: duas janelas do **mesmo app**, solicitar fechamento
de uma, verificar outra viva; abrir documento não salvo e recusar
diálogo; confirmar que o card restaura sem esconder processo; testar
non-XDG sem fechamento forçado. Manter o gate de primeira sessão com
launcher/status/safe-area da integração.
