# Plasma Mobile 6.8.4: Recents, efeitos e serviços do handset Rodin

**Escopo:** fonte oficial KDE, inventário estático do runtime, recibos do worker DSI. Nenhum teste adicional ou alteração no telefone, drivers, KWin ou Mesa nesta auditoria. Não confundir efeito configurado, conhecido, suportado, carregado e ativo.

## 1. Por que `mobiletaskswitcherEnabled=true` não era suficiente

O efeito é um **KPackage declarativo QML**, não um plugin C++ autônomo carregado da pasta de efeitos desktop. [KDE Developer: efeitos KWin](https://develop.kde.org/docs/plasma/kwineffect/) documenta essa estrutura; o [Plasma 6.8.4](https://github.com/KDE/plasma-mobile/tree/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/kwin/mobiletaskswitcher) instala `/usr/share/kwin/effects/mobiletaskswitcher/metadata.json`, `contents/ui/main.qml` e um módulo QML C++ separado.

Na fonte [KWin v6.8.4, 0fc378024a1bc85c6105a347cba626e2e9051bb6](https://github.com/KDE/kwin/tree/0fc378024a1bc85c6105a347cba626e2e9051bb6):

1. [ScriptedEffectLoader::findEffect/isEffectSupported](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/effect/effectloader.cpp#L90-L97) exige metadados reconhecidos por KPackage e [ScriptedEffect::supported](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/scripting/scriptedeffect.cpp#L199-L202).
2. [EffectsHandler::animationsSupported](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/effect/effecthandler.cpp#L1412-L1420) respeita `KWIN_EFFECTS_FORCE_ANIMATIONS=1` se a variável existir (outro valor desativa); sem override, [WorkspaceScene::animationsSupported](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/scene/workspacescene.cpp#L861-L864) retorna falso quando EGL do render device primário é software. Isto explica o gate geral da API, não prova a causa exata em cada boot.
3. O perfil anterior do benchmark DSI ainda escrevia `AnimationDurationFactor=0` no HOME privado. Esse é fator de duração, **não** o mesmo gate de capacidade. Compositor hardware já comprovado, a tentativa do worker com override privado de animações e fator 0,65 passou a reportar **supported=true**.
4. [loadDeclarativeEffect](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/effect/effectloader.cpp#L168-L201) carrega o main.qml em QQmlEngine, cria um ScriptedQuickSceneEffect e conclui criação. Não chama o gate ScriptedEffect::supported. O próprio [QuickSceneEffect](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/effect/quickeffect.cpp#L210-L213) pressupõe composição OpenGL. Qt Quick deve usar GLES/OpenGL no KWin já acelerado, não forçar software.

### Erro primário confirmado na sessão DSI

Mesmo com `supported=true`, `loadEffect` respondeu falso; `loaded=false`. O log físico do worker identificou por duas vezes **TaskList.qml:129:33 — Type annotations on default parameters are not supported**. A sequência de dependências é main.qml → TaskSwitcher.qml → TaskList.qml. A assinatura existe também na [fonte exata](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/kwin/mobiletaskswitcher/package/contents/ui/TaskList.qml#L129); o arquivo comparado com a da imagem coincide em SHA256 d64c29d4af10c4aa1f0fdbfcfcc79c04790b2061ad8d8ce14568bd9a3a3f45b5.

A varredura do pacote encontrou três funções que combinam parâmetro tipado e valores default:

| Arquivo/linha | Ajuste mínimo de compatibilidade proposto |
|---|---|
| TaskList.qml:129 `setTaskOffsetValue(value: int, immediately = ..., taskEasing = ...): void` | Retirar anotações da assinatura, preservar os defaults e corpo. Há chamadores com offset fracionário e `baseTaskOffset` real; não introduzir arredondamento artificial. |
| TaskSwitcherHelpers.qml:235 `openApp(index: int, duration = ..., horizontalEasing = ...): void` | Idem. |
| TaskSwitcherHelpers.qml:256 `animateGoToTaskIndex(index: int, duration = ..., easing = ...): void` | Idem. |

Há também `dynamicDuration(left = true): int` em TaskList:106 (somente retorno tipado); não modificar sem necessidade demonstrada. O editor/parser Qt6 do PC aceitou tanto a fonte original quanto a modificada; portanto **não reproduziu o erro do runtime Rodin** e não é gate suficiente. Correção deve ser aplicada somente em bind isolado pelo worker Plasma e reprovada se o runtime ainda apresentar erros. Sem recompilar KWin/driver para bug QML.

## 2. Empacotamento e ABI: verificações offline

A árvore da imagem arquivada contém `plasma-mobile 6.8.4-1`, `kwin 6.8.4-3`, Qt 6.12.1, KPackage 6.33; plugin de estrutura `usr/lib/qt6/plugins/kf6/packagestructure/kwin_effect.so`, metadata declarative e módulo `org.kde.plasma.private.mobileshell.taskswitcherplugin` sob `usr/lib/qt6/qml`. Comparei os símbolos dinâmicos de link do plugin com libkwin distro e com o binário candidato isolado da CI 52890062671, sem carregar ELF:

| Artefato | SHA256 |
|---|---|
| metadata.json | dc5f0bc52ac09e89056c0db0a7594e99e93c8c6ce9c202bb20ca798f4712585d |
| libmobiletaskswitcherplugin.so | 3979d2fb0f8c3a4c6b81041f50f7919539577da3669916c2d6d18f6bab946636 |
| kwin_effect.so | b32bb3d6ad9d1777ba363e9c203404db7edd60f0a297e140ddb16bb48fef7e5a |
| libkwin original | 3c827d6b5300a909ff67236f81f819a85e45e758d446d5cc7faee670426309f7 |
| libkwin candidato | 486f9b9340777bb154c419d2f1e3a704ab43012d139b0561b73ea94b944e0828 |

261 símbolos undefined no plugin; **38/38** resolvidos pelo libkwin original estão presentes no candidato. Isso reduz a hipótese de símbolo exportado perdido; não garante ABI de classes C++ nem execução completa. O erro real observado é de assinatura QML.

## 3. Contrato de funcionamento móvel

[Plasma Mobile Dev Log (gestos)](https://plasma-mobile.org/2025/06/18/dev-log/), [Plasma 6](https://plasma-mobile.org/2024/03/01/plasma-6/), [Plasma 6.5](https://plasma-mobile.org/2025/11/10/plasma-6-5/) e [configuração exata do envmanager](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/envmanager/config.h#L38-L85) estabelecem o objetivo.

| Função | Esperado / dependência | Estado no Rodin / aceite |
|---|---|---|
| Recents / alternar apps | **Essencial:** `mobiletaskswitcher=true`, QML do KWin e módulo QML, Activities, kglobalaccel. | Suporte passou com override; carregamento falhou por QML. Após correção, duas janelas diferentes, abrir, alternar, fechar individual sem fechar outro app, voltar e repetir. |
| Home / botão do painel | **Essencial:** plasmashell D-Bus /Mobile. [NavigationPanelComponent](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/taskpanel/qml/NavigationPanelComponent.qml) chama openHomeScreen. | Home visível em capturas, interação real separada da prova de Recents. |
| Botão Recents | [TaskPanel](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/containments/taskpanel/taskpanel.cpp#L25-L32) invoca `org.kde.kglobalaccel /component/kwin ... invokeShortcut "Mobile Task Switcher"`. | Verificar componente e `activeEffects` no bus privado, clique físico e captura de thumbnails reais. |
| Gestos inferiores | [main.qml](https://github.com/KDE/plasma-mobile/blob/31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0/kwin/mobiletaskswitcher/package/contents/ui/main.qml) só registra gesto quando navigationPanelEnabled=false e drawers fechados; swipe rápido Home, manter Recents, lateral alternar. | Não confundir clique de botão com gesto físico; testar ambos em modos separados. |
| Back / fechar | O botão direito upstream fecha janela ou esconde teclado, não é Back Android universal. Gesto de retorno exige suporte do app/protocolo. | Não mapear genericamente Back para fechar app. |
| Maximizar, tiling, docked | **Essencial:** `convergentwindowsEnabled=true` é script de KWin, não efeito; handset maximiza e bloqueia mover; docked permite comportamento desktop. | Layout empilhado demonstrado em bancada; validar gestos reais e alternância handset/docked. |
| Statusbar / quick settings / notificações | **Essencial:** plasmashell + notifications; NW/BMS/BT/energia reais via serviços do sistema. | Drawer em retrato comprovado, atalhos individuais dependem do serviço/hardware. Ocultar controles sem provider, conforme projeto upstream. |
| OSK | **Essencial:** `VirtualKeyboardEnabled=true`, InputMethod desktop do plasma-keyboard, text-input. | Pacote 6.8.4 presente; confirmar abrir/dispensar, área útil, português e comportamento de apps; não confundir cliente QT_IM_MODULE com compositor. |
| Bloqueio / autenticação | kscreenlocker (tema mobile), PAM e entrada segura; modo nested usado `--no-lockscreen` para testes não prova lock real. | Teste de PIN/teclado dedicado sem enfraquecer autenticação; power e desbloqueio no painel físico dependem do dono do assento. |
| Áudio / Wi-Fi / Bluetooth / modem / rotação / bateria | PipeWire/WirePlumber, NetworkManager, BlueZ, ModemManager, iio-sensor-proxy, UPower. | Pacotes constam no rootfs; disponibilidade de um serviço/dispositivo e telemetria honesta devem ser medidas. Não ligar/emitir RF para provar ícone. |
| Energia / brilho | PowerDevil, logind, backlight; Caffeine, botão Power e quicksetting. | D-Bus privado não garante acesso a dispositivos físicos. Não alterar drivers. |
| Captura/portal | xdg-desktop-portal+kde; consentimento e destino da sessão. | Provar captura privada/segurança; não contar apps protegidos do host. |
| Haptics/FOD/lanterna/câmera/Waydroid | Opcionais conforme hardware/backends efetivos, não requisito para efeito Recents. | Exibir apenas quando provider real estiver pronto. |

**Efeitos cosméticos não são requisito:** upstream explicitamente desativa blur e screenedge (realce azul de borda) no mobile. Slide, translucency, scale, wobbly, fadedesktop, backgroundcontrast, windowaperture/windowsview/overview desktop não precisam estar todos carregados. Alguns são mutuamente concorrentes e outros só ficam ativos durante sua animação. Um único efeito essencial em idle pode estar loaded=true, active=false normalmente.

### Gate mínimo no bus privado

Consultar propriedades `listOfEffects`, `loadedEffects`, `activeEffects` em `org.kde.KWin /Effects org.kde.kwin.Effects`, comparar o efeito declarativo com um scripted conhecido (fade/maximize), consultar isEffectSupported; se necessário, executar uma única chamada loadEffect e ler retorno booleano, log QML e estado carregado. Depois acionar o atalho oficial e realizar teste de interface. Não habilitar defaults cosméticos só porque estão false. O resultado físico compete ao worker Plasma; nenhum dispositivo foi aberto para escrever este documento.
