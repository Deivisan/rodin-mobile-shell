# Sailfish OS no Rodin · avaliação da adaptação nativa

**Estado físico em 31/12/2026 UTC: o exemplo aberto do Lipstick iniciou no Rodin, atendeu um cliente Wayland e produziu um frame em software; a interface Sailfish e o boot do sistema não. Zero capturas da interface.** O
kernel Rodin .166 é candidato à adaptação nativa. Não foi localizada uma imagem
ou adaptação Sailfish específica para o Rodin pronta para instalar. Isso é um
resultado da busca nas fontes consultadas, não prova de que inexista um port
privado. Na avaliação inicial só se inspecionaram metadados; os ensaios físicos do estágio seguinte estão registrados abaixo.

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

## 31/12 · avanço: catálogo ARM64 Sailfish 5.2.0.22

A busca adicional confirmou o [port nativo Pine64](https://forum.sailfishos.org/t/sailfish-community-news-1st-december-pine-logs/13664)
e o port do PineTab2 [documentado pelo projeto](https://pine64.org/documentation/PineTab2/Software/Releases/#sailfish_os);
o [script comunitário](https://github.com/sailfish-on-dontbeevil/flash-it/tree/ec0a8718d1464ff0c45ffbd8a940f554aae0c6b6)
é referência de empacotamento, não deve ser executado no Rodin. Estes ports
comprovam a abordagem nativa em outros dispositivos, não a compatibilidade
do kernel ou BSP deles com o nosso.

Foi possível obter somente a **metadata** do catálogo Jolla 5.2.0.22 (ARM64,
3.759 entradas) e do OBS native-common ARM64 (127 entradas). O repomd Jolla
tem assinatura verificada contra a chave publicada (fingerprint
`BE6885DC16FA9420BA2DA558CB2904D42F7DA79C`); a autenticidade dessa chave é
baseada no HTTPS do próprio repositório e deve ser confirmada independentemente
antes de instalar. O repomd do OBS apresentou HTTP 404 para assinatura
destacada e chave nesses endpoints; seu SHA e os dados comprimidos foram
fixados, não se atribui confiança criptográfica de assinatura a esse índice.

O [manifesto de staging](sailfish-native/manifest.json), extraído desses
catálogos, registra 35 RPMs candidatos/impedidos (nome, arquitetura, versão,
licença declarada, caminho, SHA e contagem de dependências diretas).
A licença e a localização foram medidas, não inferidas:

| Pacote | Licença declarada / decisão |
|---|---|
| `lipstick-qt5` (0.37.6.2), Qt 5.6.3, glibc 2.41, Wayland 1.24 | Revisar código/licenças livres, dependências e ABI ARM64; candidatos da base Qt, não interface completa |
| `lipstick-jolla-home-qt5` (1.27.18.2), `jolla-settings` (1.2.5), `sailfishsilica-qt5` (1.2.157), `sailfish-shell-libs` e `sailfish-window-manager-libs` | **Proprietary**, em `non-oss/`; bloqueados para staging/redistribuição sem os termos adequados |
| `mesa-libEGL`, `mesa-libgbm`, `mesa-dri-drivers` e Qt Wayland do native-common | Fontes da rota genérica; índice sem assinatura verificada. Mesmo com assinatura, a Mesa genérica não substituiria a nossa mesa-kbase. |

O [verificador](sailfish-native/validate.py) é offline: exige os hashes
pinados, compara as entradas, testa o fingerprint e a assinatura Jolla com
uma chave temporária. O [coletor](sailfish-native/fetch-metadata.sh) baixa só
metadados em diretório novo e não instala pacote algum.

```sh
cd research/sailfish-native
./fetch-metadata.sh /tmp/rodin-sailfish-meta
./validate.py /tmp/rodin-sailfish-meta
python -B -m unittest -q
```

**Aceite medido:** assinatura Jolla, os dois hashes de índices e os 35
registros conferidos; sete testes offline (hash inválido, classificação
proprietária/non-oss, índice não assinado, licença/chave ausente). A seleção
não é fecho de dependências, rootfs ou permissão de redistribuição, e os
7 RPMs native-common permanecem bloqueados. Nesse primeiro estágio, nenhum RPM foi baixado.

A próxima etapa concreta é resolver um fecho somente de componentes
permitidos em CI, verificando assinaturas individuais e aplicando a análise
de ABI Qt/QPA, EGL/GBM e da configuração pinada .166. Um cliente Qt próprio
num namespace isolado no Rodin seria prova de integração básica, **não**
prova de Sailfish completo. O homescreen e as Configurações reais exigem
explicitamente os componentes não livres acima, acesso sob seus termos e
adaptação própria; sem isso não se executa a sessão. Glacier/Nemo é outra
interface aberta, com nome e validação próprios. Não tocar na sessão DSI
nem nos drivers globais para tentar desbloquear o port.

## Prova no próprio Rodin: o que passou e onde parou (31/12 UTC)

| Gate | Resultado físico |
|---|---|
| Compatibilidade básica | **PASS**: kernel nativo 6.6.166, AArch64 e DT MT6899. Loader, glibc 2.41, libffi e ambos os lados de Wayland 1.24 do repositório Sailfish completaram um round-trip e enumeraram `wl_shm` no socket privado. Sem QEMU e sem usar o display Arch. |
| Executável e framework | **PASS**: catálogo core assinado; plano de 79 RPMs livres (36.173.317 bytes). O prefixo final contém 77 loaders/bibliotecas ELF no caminho real de carregamento. O loader resolve o binário upstream `simplecompositor`; `dlopen(RTLD_NOW)` resolve `liblipstick-qt5.so.0` e `qVersion()` responde **5.6.3** usando apenas bibliotecas do prefixo. É prova de ABI, não de composição. |
| Inicialização do exemplo LGPL | **PASS para serviço Wayland**: com o Qt offscreen, o cliente independente enumerou `wl_compositor` na saída privada e a cena QtQuick upstream executou temporizadores. O primeiro SIGABRT era o plugin QPA sem FreeType: incluímos seus três SONAMEs (FreeType, fontconfig e bzip2). O supervisor encerrou a sessão no timeout, não foi travamento espontâneo. O exemplo original aponta para dois JPEGs do álbum Jolla não fornecidos; a prova de pixels do próximo gate usa somente padrões próprios. Não é teste de Mali, DSI ou da UI proprietária. |
| Pixels do exemplo aberto | **PASS em CPU**: o 4º swap do EGL contém as duas camadas do padrão, 240 × 400. O renderer identificado foi **softpipe**; não implica Mali, DSI, toque ou UI Jolla. |
| Interface Jolla, Settings e Silica; boot; apps Android | **NOT TESTED**. Nenhum RPM proprietário foi baixado, nenhum termo foi aceito e não há rootfs pronto para iniciar. Zero imagens elegíveis para a galeria. |

A medida é de integridade pelo SHA-256 do pacote fixado no catálogo cuja assinatura
foi conferida; não alegamos validação de uma assinatura individual de cada RPM.
O plano resolve dependências por SONAME do exemplo aberto (não resolve todos
os recursos, plugins, unidades, contas ou serviços de um rootfs). Os dois
RPMs opcionais livres de QPA offscreen e QtQuick foram verificados à parte.
Nenhuma Mesa foi instalada no sistema do aparelho. A imagem temporária foi
montada somente leitura, em namespace privado, e o processo rodou sem root.
A isolação não oferece GPU, tela física, rede, serviços Android ou D-Bus do
sistema. Arquivos temporários e processos removidos após a prova.

**Reprodução no PC** (requer Python, GnuPG, bsdtar, compilador cruzado AArch64,
headers Wayland, readelf e erofs-utils; usar caminhos novos em disco com folga):
```sh
cd research/sailfish-native
d=$(mktemp -d)
./fetch-metadata.sh "$d/md"
./stage_free.py "$d/md" "$d/rpms"
./prepare_free_probe.sh "$d/rpms" "$d/wayland"
./resolve_lipstick.py "$d/md" > "$d/plan.json"
./prepare_lipstick.py "$d/md" "$d/rpms" "$d/full"
./make_link_image.py "$d/full" "$d/prefix" "$d/link.erofs"
python3 add_qpa.py "$d/md" "$d/rpms" "$d/prefix"
python3 add_plugin_libs.py "$d/full" "$d/prefix"
mkfs.erofs -zlz4 -T 0 -U 87815b48-1c56-4799-9079-b656b92b273a "$d/qpa.erofs" "$d/prefix"
fsck.erofs "$d/qpa.erofs"
python3 -B -m unittest -q test_free test_validate
```

[Recibos sanitizados](sailfish-native/native-free-receipts.txt). O
[teste IPC](sailfish-native/run_free_probe.sh) consome um tar de `lib/`
e `probe` do prefixo `wayland` por stdin, como usuário comum. A
[prova do linker](sailfish-native/run_lipstick_link.sh) recebe SHA e tamanho
de `link.erofs` como argumentos e a imagem por stdin, em **novo** namespace
privado de mounts no Rodin. Recusa outro kernel/DT, imagem errada, armazenamento
não temporário ou amostra térmica inadequada. O [teste opcional QPA](sailfish-native/isolate_qpa.sh)
é o trecho adicional da mesma sessão privada, com a segunda imagem, e não troca
o ambiente interativo. Não versionamos imagens nem binários.

**Do laboratório à interface real.** O [HADK oficial](https://hadk.sailfishos.org/mic/)
prevê uma imagem por versão, padrão de pacotes e adaptação do aparelho. Não
identificamos uma receita ARM64 universal que substitua a adaptação Rodin.
O caminho documentado para PinePhone/Jolla C2 é referência, não um rootfs para
copiar: é outro hardware. A [EULA](https://jolla.com/sailfish-eula) distingue
software livre sob termos próprios de uso pessoal não comercial da parte
licenciada; obter ou usar esta última já implica aceitação. A Jolla [oferece o Sailfish para desenvolvimento de ports comunitários](https://commerce.jolla.com/products/sailfish-os-voluntary-subscription), mas ter acesso público ao RPM não dá permissão geral
de redistribuí-lo numa ROM pública. O próprio guia proíbe acrescentar extras
como AppSupport/Exchange. Antes de obter a UI fechada para uso pessoal,
confirmar a rota de obtenção independentemente do produto, os termos aplicáveis
e o aceite do titular; para distribuição, verificar as permissões da imagem
comunitária para os pacotes exatos. Não extrair de um produto licenciado para
outro aparelho, nem confundir o exemplo aberto com a UI Jolla. O próximo salto é uma receita HADK por dispositivo e a sessão Jolla correspondente sob os termos aplicáveis: este laboratório não tem rootfs de boot ou Home oficial.


### O frame diagnóstico (não entra na galeria de interfaces)

<a href="sailfish-native/native-lipstick-test-frame.png"><img src="sailfish-native/native-lipstick-test-frame.png" width="144" alt="Frame nativo do exemplo Lipstick: duas camadas de padrões de teste, não o Home Sailfish" /></a>

O álbum Jolla referido pela [cena exemplo upstream](https://github.com/sailfishos/lipstick/blob/3d242d6359b853ec4b51cea784a484c0eff0bb77/tools/simple-compositor/simplecompositor.qml)
não acompanha os pacotes livres. Preservamos a lógica de imagens sobrepostas e
temporizador, trocando **só as duas URLs de entrada** por um xadrez e anéis
procedurais nossos. O programa que produziu o frame foi o executável ARM64
`simplecompositor` da Jolla no **Rodin**, não um desenho montado no PC.
O adaptador de ensaio transforma a solicitação de janela nativa nula do
plugin `minimalegl` em um pbuffer EGL **real** de 240 × 400; não desenha a cena.
Ele lê os pixels em `eglSwapBuffers`. A cena iniciou usando o modo de
diagnóstico de handover do próprio Lipstick, sem fingir que o serviço de
energia ou sensores estava presente. A biblioteca de rasterização da Jolla
rodou **somente na cápsula**, sem dispositivos de GPU e com renderer
`softpipe`. Nenhum driver do Arch foi atualizado.

O frame 4 teve 54.000 pixels na faixa fria e 17.602 na faixa dourada. O PNG
publicado contém exatamente os RGB do PPM capturado; o host converteu o
contêiner, não os pixels. SHA-256 do PPM:
`40a85e00fc728ae3937554577b111a267b8712e482bb1ace0ee14df0f84c5909`;
do PNG: `a685f688c0534f163bfb69943d4fe581e6022cfbef6eda55053f0ee59175851e`.
O teste registrou cliente Wayland independente e o timeout esperado; não
restaram processos nem diretórios de sessão. Sem prova de interface oficial,
aceleração Mali, painel físico, multitarefa, toque ou boot.

Para reproduzir o ensaio de pixels após preparar o prefixo acima:
```sh
python3 prep_render_diag.py "$d/md" "$d/rpms" "$d/prefix"
python3 add_plugin_libs.py "$d/full" "$d/prefix"
mkfs.erofs -zlz4 -T 0 -U 87815b48-1c56-4799-9079-b656b92b273a "$d/render.erofs" "$d/prefix"
fsck.erofs "$d/render.erofs"
```
Na **mesma** sessão controlada do runner QPA, usar essa imagem, seu SHA/tamanho
atuais e `SF_RENDER_DIAG=1`. Só o processo sandboxado recebe as opções de
EGL e o adaptador de testes. Capturar o stdout localmente, sem imprimir a linha
base64; `python3 verify_frame.py RECIBO NOVO.png` exige prova nativa, resposta
do compositor, dimensão certa, SHA dos pixels e as duas cores antes de salvar.
Não instalar o adaptador em uma sessão normal. Critério para uma **interface**
Sailfish: Home e Settings verdadeiros e interativos em userspace autorizado,
não este frame.

### A rota da interface de verdade: padrão comunitário da Jolla

**0 capturas da Home/Configurações no Rodin.** A prova de pixels acima é de um
programa de exemplo; ela não contém a UI oficial. Para ver o desenho original
enquanto se faz o port, a Jolla publica [referências visuais de Home, Eventos,
menu superior e gaveta](https://docs.sailfishos.org/Develop/Apps/UI/#ux-framework).
São referências externas, não capturas do POCO.

**Resultado novo, sem baixar RPMs:** revalidamos em bancada a assinatura e o
SHA do catálogo ARM64 de 5.2.0.22 já em cache. Há uma cadeia literal de
dependências RPM; o nome na coluna seguinte consta em `requires` do anterior.
São os primeiros nós, não o fecho completo.

| Nó do catálogo | Arquitetura | Requisito observado | SHA-256 do RPM no índice (prefixo) |
|---|---|---|---|
| `patterns-sailfish-ui 1.1.34` | noarch | lipstick-jolla-home-qt5 | `48f880775d0e1e10` |
| `lipstick-jolla-home-qt5 1.27.18.2` | aarch64 | jolla-settings | `7ddca2ed04b4561f` |
| `jolla-settings 1.2.5` | aarch64 | sailfishsilica-qt5 | `c59d967f3935ed70` |
| `sailfishsilica-qt5 1.2.157` | aarch64 | Qt Quick, fontes e recursos gráficos | `422b375a1fac463f` |

O [guia oficial de padrões](https://docs.sailfishos.org/Reference/Software_Packaging/Patterns_and_Images/)
confirma que este padrão traz a sessão de usuário Qt/Wayland e o homescreen
Jolla; a [configuração de hardware upstream](https://github.com/mer-hybris/droid-hal-configs/blob/bec4b2f66b718775bee26c883ca27f602ffd7606/droid-configs.inc)
o inclui por padrão salvo opção de remoção. Portanto **não é necessário comprar
licença Xperia para pesquisar um port comunitário**. O [HADK](https://hadk.sailfishos.org/mic/#allowed-content-in-your-sailfish-os-image)
distingue a seleção padrão dos extras que não se deve inserir (AppSupport,
Exchange, codecs etc.). Isso não dá autorização geral para copiar RPMs ou
reaproveitar uma imagem comercial de outro produto.

**O que destrava o ensaio privado:** o titular lê e confirma a
[EULA para uso pessoal não comercial](https://jolla.com/sailfish-eula/);
o próprio download/uso dos componentes licenciados é tratado como aceite
pela Jolla. Nenhuma aceitação, login, consulta a dados pessoais, aquisição
ou instalação foi realizada pelo agente nesta etapa. Depois disso, usar a
rota de adaptação comunitária, conferir o fecho de dependências do padrão e
seus serviços (MCE, D-Bus privado, sessão Qt e configurações) e montar um
userspace auxiliar, sem importar boot, BSP ou firmware alheios. Validar
primeiro **Home real → abrir Configurações → voltar à Home pela navegação da UI**,
registrando pacotes em execução, Wayland, dimensão, renderer, entrada e
hashes das capturas. A prova poderá ser aninhada no Rodin; não chamar de boot
da distribuição nem de GPU acelerada sem evidência. Não publicar binários,
imagens de rootfs ou capturas com elementos protegidos sem verificar a permissão
aplicável à publicação; não confundir uma galeria privada com distribuição
pública. Não há mudança no DAC do dispositivo, compositor ou drivers.

[Nemo Glacier](https://nemomobile.net/glacier-home/) tem Home e Configurações
próprias sobre Lipstick. É alternativa aberta separada; seus pixels não
preenchem a meta de capturas da Home oficial do Sailfish.
