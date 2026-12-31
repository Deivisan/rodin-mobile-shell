# Sailfish OS no Rodin · avaliação da adaptação nativa

**Estado em 30/12/2026: não instalado, sem boot e sem capturas no Rodin.** O
kernel Rodin .166 é candidato à adaptação nativa. Não foi localizada uma imagem
ou adaptação Sailfish específica para o Rodin pronta para instalar. Isso é um
resultado da busca nas fontes consultadas, não prova de que inexista um port
privado. Nesta avaliação, nenhum processo foi iniciado no telefone.

## Separar sistema, compositor e emulação

| Opção | O que é | Decisão para o Rodin |
|---|---|---|
| Sailfish OS nativo | Sistema com rootfs ARM64 próprio, pacotes RPM, sessão Qt 5/Wayland e homescreen Jolla sobre o framework Lipstick | Avaliar como port separado. Não instalar por cima do rootfs Arch nem contar como uma sessão pronta no seletor. |
| Lipstick | [Framework aberto](https://github.com/sailfishos/lipstick/tree/3d242d6359b853ec4b51cea784a484c0eff0bb77) para homescreens móveis, não o homescreen comercial completo | Útil para estudar protocolos e integração; uma execução isolada não equivale a iniciar Sailfish. |
| Emulador do SDK | Imagem x86 de desenvolvimento, reduzida; o [SDK oficial](https://docs.sailfishos.org/Tools/Sailfish_SDK/Installation/) exige VirtualBox para o emulador e aceitação de licença | Fora da prova física solicitada. Não instalado; sem aceite de termos ou uso de imagem derivada de terceiros. |
| Nemo Mobile / Glacier | [Distribuição própria](https://nemomobile.net/installation/), baseada em openSUSE Tumbleweed, com [interface Qt 6 sobre Lipstick](https://nemomobile.net/glacier-home/) | Outra interface, não substituto nem prova Sailfish. A preparação da imagem x86 foi interrompida antes do boot quando o escopo passou a ser apenas o Rodin físico. |
| Android AppSupport | Componente comercial da Jolla para aparelhos/licenças elegíveis | Não disponível como parte do port comunitário proposto. Waydroid é uma frente alternativa independente; não comprova compatibilidade do AppSupport. |

Fontes de distribuição: [dispositivos e ports comunitários da Jolla](https://docs.sailfishos.org/Support/Supported_Devices/),
[arquitetura](https://docs.sailfishos.org/Reference/Architecture/),
[empacotamento por variante](https://docs.sailfishos.org/Reference/Software_Packaging/),
[licença do Sailfish OS](https://jolla.com/sailfish-eula) e
[Android AppSupport](https://docs.sailfishos.org/Support/Help_Articles/Android_App_Support/).
Não publicar rootfs, imagens de VM ou componentes proprietários sem direito de
redistribuição. Um [SDK Target ARM64](https://docs.sailfishos.org/Develop/Apps/Your_First_App/)
é ambiente de compilação, não imagem de boot para o telefone.

## O que o .166 permite reaproveitar

A [arquitetura oficial](https://docs.sailfishos.org/Reference/Architecture/)
separa o kernel e os drivers do middleware e da interface. Ela prevê tanto
drivers Linux nativos quanto uma adaptação sobre BSP Android via libhybris.
Começaria pelo caminho **nativo**: usar a coorte já comprovada do Rodin e
adaptar o userspace, sem importar kernel, DT ou firmware de outro telefone.
O [port comunitário do Jolla C2](https://git.abscue.de/linux-mainlining/sailfish-os/localbuild/-/blob/b7d7c3d29e48e2613881830de1c4fc3788e8f3fc/README.md)
é referência concreta de receita ARM64 com `hw-native-common`, imagem e BSP
por aparelho. Seus arquivos de hardware e instalação não são portáveis para
o MT6899. Sua [matriz pública](https://forum.sailfishos.org/t/mainline-linux-kernel-for-the-jolla-c2/21382)
também não dá AppSupport funcional para essa adaptação.

| Camada | Base do Rodin comprovada no Arch | Prova faltante no Sailfish |
|---|---|---|
| Boot e storage | [Coorte .166, tag 015870cf3f8a4237](https://github.com/Deivisan/arch-linux-rodin/blob/1b8477516866d3da8dda2d055036c37d8eaa57f7/docs/swarm/kernel-release-psci-v2-20261229.md); root ext4 local e systemd têm recibo físico | Compor rootfs ARM64 legítimo e fechar o handoff de initramfs, módulos, firmware, udev e unidades sem substituir o Arch. |
| Tela e GPU | DSI 1220×2712; Mali-G720 em `/dev/mali0`; [EGL GLES e PanVK comprovados com mesa-kbase](https://github.com/Deivisan/arch-linux-rodin/issues/538#issuecomment-8222588702) | Provar Qt/QPA e Lipstick contra o EGL/GBM da coorte a partir de prefixo isolado. Não pressupor render node DRM nem que Vulkan já funcional resolva o QPA. |
| Toque e energia | [Goodix com evdev e três dedos em teste físico](https://github.com/Deivisan/arch-linux-rodin/issues/31#issuecomment-8229679171) | Qt evdev, escala, orientação, teclado e gestos; adaptar MCE/DSME só após separar power, brilho, bloqueio e DPMS sem tomar controle da sessão Arch. |
| Rede, áudio e estados | [Cold boot .166 com WLAN/DHCP/SSH](https://github.com/Deivisan/arch-linux-rodin/blob/1b8477516866d3da8dda2d055036c37d8eaa57f7/docs/rodin-coldboot-dddd-checkpoint-2026-12-25.md); [janela de drivers](https://github.com/Deivisan/arch-linux-rodin/blob/1b8477516866d3da8dda2d055036c37d8eaa57f7/docs/swarm/janela-fisica-20261230.md) não comprova hardware completo | ConnMan, PulseAudio/ALSA e respectivos serviços devem ser testados sem tomar as rotas e dispositivos do Arch. Câmera, modem, sensores, carga e política térmica continuam gates próprios; não expor controles sem provedor funcional. |

A versão do Linux, isoladamente, não confirma compatibilidade. O
[`mer-kernel-check`](https://github.com/mer-hybris/mer-kernel-check/tree/e6b57641e65b8cd88b9daa92e668a2f389a32a4d)
é uma referência histórica vinculada pela documentação de arquitetura; precisa
ser aplicado e interpretado para os pacotes e a adaptação escolhidos, não como
certificado de boot. A [rota HAL da Jolla](https://docs.sailfishos.org/Develop/HADK/)
também não comprova compatibilidade com o BSP/vendor presente no Rodin ou
com a versão Android instalada.

## Gates para liberar uma prova no próprio telefone

1. **ROOTFS/LICENÇA — BLOCKED:** selecionar versão e repositórios Sailfish
   permitidos, preparar padrão de pacotes da variante ARM64, separar firmware
   e componentes de redistribuição restrita e registrar manifestos/hashes.
   Não usar rootfs de Xperia, Jolla C2 ou SDK como se fosse imagem do Rodin.
2. **ADAPTAÇÃO — NOT_TESTED:** inventariar a imagem, conferir Kconfig e
   dependências dos módulos contra a coorte .166, validar unidades e portas
   do Qt/GBM/DRM, udev e evdev. Primeiro executar somente um cliente Qt
   real dentro de uma sessão Wayland isolada **no Rodin**, se houver
   userspace adequado e o operador liberar a sessão; isso não é boot do OS.
3. **BOOT — NOT_TESTED:** só com proposta de root separado e reversível,
   confirmação do estado ao vivo, janela exclusiva, rollback real e
   aprovação específica. Não substituir o Arch existente, não tocar Android
   B, `userdata`, `super` nem firmware. Seguir a
   [guarda de transição do projeto](https://github.com/Deivisan/arch-linux-rodin/blob/1b8477516866d3da8dda2d055036c37d8eaa57f7/docs/runbook-arch1.md).
   Uma raiz auxiliar deve permitir voltar ao Arch sem consumir tentativas
   de boot à toa.
4. **INTERFACE — NOT_TESTED:** registrar saída e renderer, Home, Configurações,
   dois apps reais no seletor e gesto que muda de app; testar toque físico
   e teclado separadamente. Fazer capturas desse estado, sem expor dados
   pessoais e só com conteúdo cuja publicação seja permitida.

**Resultado desta frente:** 0 capturas elegíveis para a galeria, 0 instalações,
0 alterações no aparelho. O próximo trabalho é compor e validar a adaptação
ARM64; testar uma VM x86 não fecha nenhum desses gates físicos.
