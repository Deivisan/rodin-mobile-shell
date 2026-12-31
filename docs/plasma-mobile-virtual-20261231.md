# Plasma Mobile 6.8.4 — sessão virtual ARM64 no PC (2026-12-31)

**PASS (bancada/QEMU-user): KWin + Plasma Shell Wayland real.** Nada deste recibo comprova scanout, Mali-G720, touch físico ou autonomia no Rodin. Nenhuma escrita no aparelho, reboot, troca de slot, pacote/serviço global ou substituição do Umbriel.

## Pinos
- [Actions #3](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/51806160299), PASS 8m37s, build af3303cd010544938cbd74091c0823a44ab527ec, Plasma Mobile v6.8.4 upstream 31aaf38d87cf34b01a59773b3a8fcb2da9a5efa0.
- ZIP 7.108.777 B SHA-256 aa6ea2edeaf21089effb9d96d7b4b8a9499adb84f61f9681370beed9a241a62e; payload tar.zst SHA-256 7dd79ab77f2a914101b29b3ddddbe05a143f1ba7c50d7866eef878b14c142c08. BUILDINFO/NEEDED preservados em [visual-qa](../visual-qa/plasma-virtual-20261231/).
- O tar contém só o shell. Runtime instalado com 433 pacotes oficiais ALARM assinados, em userspace ARM64 isolado (archive sanitizado já existente, sem dados privados). KWin 6.8.4-3, plasma-workspace 6.8.4-1, qt6-base 6.12.1-2, glibc 2.43+r22+g8362e8ce10b2-2, Mesa 1:26.3.3-1, libdrm 2.4.134-1. O shell oficial 6.8.4-1 foi sobreposto pelo tar pinado. As 12 versões periféricas divergentes estão em [abi-drift.json](../visual-qa/plasma-virtual-20261231/abi-drift.json).
- Antes do overlay: pacman -Qk kwin plasma-mobile plasma-workspace qt6-base: 2309/2039/6800/5154 arquivos, zero ausentes. Hooks tmpfiles/ACL e initramfs emitiram erros esperados por mapeamento UID e ausência de boot na bancada; transação de pacotes rc0. Não é imagem bootável.

## Isolamento e comandos
1. Preparar rootfs ALARM independente com dependências assinadas e pinos acima, QEMU-user com binfmt AArch64. Usar dois CPUs lógicos com baixa prioridade, regras de recursos do PC. /dev/udmabuf disponível no PC; nenhum card*, dispositivo de input, DSI ou socket Wayland anfitrião disponibilizado.
2. [smoke-nested.sh](../visual-qa/plasma-virtual-20261231/smoke-nested.sh) e [smoke-inner.sh](../visual-qa/plasma-virtual-20261231/smoke-inner.sh): executar na bancada com diretório rootfs e cópia smoke-inner.sh em rootfs/lab-smoke-inner.sh. UID/GID, HOME, XDG runtime e D-Bus privados. Nenhum XWayland foi iniciado (pacote transitivo presente, flag omitida). D-Bus utiliza Qt offscreen para evitar que ActivityManager tente Wayland antes do socket; KWin/PlasmaShell usam Qt Wayland. Timeout encerra a bancada. Não usar startplasmamobile dentro do Umbriel ativo, pois ele modifica HOME e inicia sessão completa.
3. Comando: kwin_wayland --virtual --socket rodin-plasma-nested --width 610 --height 1356 --output-count 1 --no-lockscreen --no-global-shortcuts 'plasmashell -p org.kde.plasma.mobileshell'.
4. Cliente Wayland independente confirmou 65 globals, wl_compositor e xdg_wm_base, output Virtual-0 610×1356@60 Hz. D-Bus próprio confirmou org.kde.KWin, org.kde.plasmashell, org.kde.ActivityManager e org.kde.KWin.ScreenShot2. [capture.py](../visual-qa/plasma-virtual-20261231/capture.py) captura Virtual-0 por D-Bus, formato raw 16, stride 2440, converte em PNG RGB sem retoques; usar só no socket próprio.
5. [touch-test.py](../visual-qa/plasma-virtual-20261231/touch-test.py): cliente fake_input autenticado limitado ao socket da bancada. Sucesso no protocolo não comprova gesto; capturar antes/depois.

## Primeira evidência visual
| Prova | Resultado |
|---|---|
| KWin aarch64, Wayland, Virtual-0 | **PASS bancada** |
| Shell móvel, wallpaper, status, navegação | **PASS visual** [home.png](../visual-qa/plasma-virtual-20261231/home.png), 99.549 cores distintas |
| Gaveta, busca e categorias | **PASS visual** [drawer.png](../visual-qa/plasma-virtual-20261231/drawer.png), 35.402 cores distintas. Chamada D-Bus precedente impede atribuir efeito somente ao gesto inicial. |
| Input sintético: swipe shade, drawer e tap recents | **FAIL_NO_EFFECT nesta fixture**. Segunda sessão isolada: requests aceitas e sincronizadas; SHA dos três quadros idêntico ao home. Não é prova contra o hardware físico. |
| Launcher por D-Bus | **PASS_VISUAL**. Segunda sessão: apenas activateLauncherMenu mudou o quadro; [home antes](../visual-qa/plasma-virtual-20261231/qa-home2.png) e [launcher depois](../visual-qa/plasma-virtual-20261231/qa-launcher2.png). |
| Teclado virtual | **PASS_VISUAL/semântico na terceira sessão** com inputmethod vinculado: disponível/ativo, cliente Wayland real com foco, visível após forceActivate e invisível após desativar. Digitação/ABNT2 **NOT_TESTED**. |
| Scanout, GLES/Kbase/Mali, touch real, sensores, energia, modem | **NOT_TESTED** |

Captura inicial uniforme decorria da inicialização lenta; shell posterior visível. Não repetir teste integral somente para esse fato. Output independente dentro do KWin, não janela do desktop atual.

## Próximo gate nativo
Confirmar /dev/udmabuf, acesso, ABI, protocolos e Mesa-Kbase do boot efetivo. KWin 6.8.4 requer OpenGL (backend Wayland depende de linux-dmabuf e renderDevice, Virtual apenas OpenGL); KWIN_RENDER_NODES permite seleção explícita, softwareDevice depende de /dev/udmabuf. Não ligar stress, tomar display master, alterar driver/frequência, Mesa global, módulo, Android/slots ou reiniciar sem coordenação. Validar socket/monitor próprio e preservar Umbriel e trabalho de drivers.

Segunda sessão com cache kbuildsycoca6 em HOME novo confirmou os hashes em [gestures.json](../visual-qa/plasma-virtual-20261231/gestures.json). O primeiro efeito de gaveta era atribuído incorretamente ao touch se considerado isoladamente; contraprova confirmou o efeito do D-Bus. A gaveta renderiza busca/categorias, mas lista de apps está vazia nesta bancada: integração de aplicativos permanece pendente.

## Teste focal do teclado (terceira sessão)

Sem repetir a regressão de gestos, acrescentamos exclusivamente --inputmethod /usr/bin/plasma-keyboard à sessão KWin ([smoke-inner-osk.sh](../visual-qa/plasma-virtual-20261231/smoke-inner-osk.sh)). Cliente QtQuick [PlasmaTest.qml](../visual-qa/plasma-virtual-20261231/PlasmaTest.qml), executado por qmlscene6 /home/lab/PlasmaTest.qml na mesma bancada Wayland com socket e D-Bus próprios. A instalação contém plasma-keyboard aarch64 6.8.4-1. D-Bus em org.kde.KWin /VirtualKeyboard, interface org.kde.kwin.VirtualKeyboard: available=true, active=true, activeClientSupportsTextInput=true; visible=false → forceActivate() → visible=true → desativar → visible=false. Captura [OSK visível](../visual-qa/plasma-virtual-20261231/osk-visible.png) (52.688 cores) mostra QWERTY American English completo e campo de texto; [OSK oculto](../visual-qa/plasma-virtual-20261231/osk-hidden.png) mostra a mesma janela sem sobreposição. [Recibo](../visual-qa/plasma-virtual-20261231/osk-receipt.json) distingue impressão de evento e digitação, ainda não medida. Chamada Overview ao KGlobalAccel não comprovou recents: quadro final mostra janela normal. Não extrapolar para gesto, Android, ABNT2 ou painel físico.
