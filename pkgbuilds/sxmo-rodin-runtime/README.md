# Sxmo-Rodin: o que de fato foi compilado

O perfil separado (0.1.0-5) usa **este runtime**; não depende de um APK Alpine/musl. Os quatro projetos vêm dos repositórios originais:

| Componente | Commit | O que entrou |
|---|---|---|
| [Sxmo](https://git.sr.ht/~mil/sxmo-utils/tree/910d05d995d4eba7049a00f99d4bdcf92cdf0da0) | 910d05d | scripts, templates, quatro auxiliares AArch64 |
| [lisgd](https://git.sr.ht/~mil/lisgd/tree/506ef43884269cdc16bb3b46358b643fd7ed8c18) | 506ef43 | reconhecedor libinput/Wayland, sem X11 |
| [wvkbd](https://git.sr.ht/~proycon/wvkbd/tree/a7a1d7fd0af0a0bb0bb5e193eb849078ad9095a6) | a7a1d7f | teclado mobintl, fonte e licença upstream; duas superfícies selecionam o painel |
| [superd](https://git.sr.ht/~craftyguy/superd/tree/a27665e2dd8add69a095ebe4c51227877922512f) | a27665e | superd/superctl estáticos ARM64, sem CGO; só um job de usuário registrado |

**Gestos e tela.** O Sxmo original rotaciona o monitor focado e o wvkbd pede ao compositor *qualquer* saída. Com um monitor virtual, era possível girar um monitor e desenhar o teclado no outro. Aqui gestos, rotação e OSK usam o mesmo DSI identificado pelo modo real. A captura lisgd recebe dimensões **físicas** 1220×2712 e a orientação equivalente à transform do Sway. A reserva inferior do teclado é **lógica** (270 px retrato / 145 paisagem), separada da escala 3. A sonda de tamanho e o teclado escolhem o mesmo wl_output.name; saída ausente ou duplicada não recebe superfície, e a desconexão do alvo fecha esse teclado. Não há coordenadas globais fixas nem segundo daemon concorrendo pelo gesto.

**Barra já no primeiro frame configurado:** template Sway inicia no rodapé a 44 px lógicos; a fonte DejaVu Sans é declarada no bloco correto, não em colors. A saída/barra/touch/OSK permanecem na DSI mesmo com VKMS focado. Em 180°, a barra migra à borda livre superior (o recorte nativo passa para baixo); as outras rotações mantêm o rodapé livre. O relógio continua disponível independente dos sensores. Na revisão -3, o único status_command usa **o exportador comum** do contrato 4d7533226026ce39920d0e8d9b225347a771b4ba em /usr/share/rodin-host-capabilities/export.py, com duração máxima 1,8 s, intervalo ~3,5 s, emissão somente se schema/scope/epoch/frescor 15 s e fontes BMS/nl80211 conferirem, sem guardar JSON ou ler sysfs diretamente como alternativa ao contrato. Ausência, timeout, bateria desconhecida ou associação incerta → indicadores ocultos; relógio continua. O pacote não instala, substitui ou altera o produtor central; ele pode ser preparado por hardware/rodin/stage.sh conforme a integração do contrato. Não lê SSID/internet. Saiu o atalho de unlock e o mapa de teclado exclusivos do Nokia N900. O ambiente da sessão descarta D-Bus do pai, usa dbus-run-session novo e não herda includes de /etc/sway/config.d, evitando importação de ativação de outra sessão. A regressão executou o wrapper com stubs de DBus/flock e recusou WAYLAND_SOCKET herdado; nenhum socket real ou screenshot do OLED.

**Limites da sessão.** Sem serviço de boot, login padrão, regras de entrada globais, doas/polkit, mudanças de brilho ou configuração de suspensão do host. O hook de entrada verifica o supervisor com timeout e só então inicia os gestos. Não sobrescreve estado bloqueado e não tenta indefinidamente se faltar hardware. Não oferece telefonia, desbloqueio, autenticação de sessão, áudio ou política de energia para o aparelho. Aplicativos do usuário não são alterados. O perfil cria um runtime novo a cada login e preserva o caminho do PipeWire; isso não comprova áudio.

**Reprodução.** Em buildroot ALARM aarch64 de bancada, audite as dependências do PKGBUILD antes de usar makepkg. Em host cross, use um CC/LD e pkg-config apontados para o mesmo sysroot arm64, GOARCH=arm64 e GOTOOLCHAIN=local. O package() precisa do texto de licença do toolchain Go; em toolchain Debian reempacotado, pode-se fornecer RODIN_GO_LICENSE apontando para o *copyright* oficial local em vez de GOROOT/LICENSE. Nossos builds usaram Clang/LLD 19.1.7, os headers/DSOs glibc reais do Arch Linux ARM e Go 1.24.4-1 do Debian. Índices ALARM core/extra/alarm da mesma rodada verificados por SHA-256; isto **não** equivale a validar assinatura de release nem fecha a transação no rootfs do POCO. O pacote não embute Sway, Mesa, wlroots nem substitui o driver kbase. Os avisos/licenças dos quatro projetos, dos módulos Go realmente vinculados e do toolchain acompanham o runtime. Fontes e recibos no Git, não os binários.

**O que passou.** Dois makepkg limpos do mesmo ambiente geraram o mesmo SHA para cada pacote. ALPM leu ambos; os quatro auxiliares, lisgd, wvkbd e os dois binários Go têm ELF e_machine=AArch64 sem RPATH/RUNPATH. As dez regressões usam os arquivos dos pacotes extraídos, em conjunto com as sete do perfil e quatro casos C de seleção de saída (resolver a DSI, padrão sem seletor, recusar ausência e duplicidade). O código do compositor e o hardware **não** são dublês de aprovação. Um ensaio distinto com o processo Sway x86-64, wlroots headless e pixman foi barrado ao abrir AF_UNIX (EPERM); não há sessão headless validada aqui, muito menos sessão ARM física.

```sh
# Nos diretórios staging já extraídos (sem privilégios, sem eventos reais):
python3 ../sxmo-rodin/test-profile.py "$perfil" "$sxmo_upstream_pinado"
python3 test-runtime.py "$perfil" "$runtime" "$checkout_contrato/hardware/rodin"
cc test-output.c $(pkg-config --cflags --libs wayland-client) -o "$tmp/test-output"
"$tmp/test-output" default && "$tmp/test-output" selected
! "$tmp/test-output" missing && ! "$tmp/test-output" duplicate
```

**Único gate de bancada restante para aprovar essa sessão.** Com lease do seat e sem substituir Mesa: resolver os dois pacotes e suas dependências, confirmar o DT e o Goodix acessível; iniciar **Sxmo-Rodin** pelo login disponível. Guardar uma captura de swaymsg get_outputs/get_inputs e wayland-info (wl_output v4/name, layer shell, virtual-keyboard, wl_seat). No **mesmo login**, com uma área de texto vazia num app de bancada, abrir o teclado pela borda inferior, escrever manualmente “rodin ç 123” e fechar; testar navegação/contexto e giro com uma saída virtual focada. Registrar tela física, retângulos e se o toque permaneceu no DSI, inclusive em paisagem. Não enviar digitação a terminal nem capturar eventos pessoais. Ausência de compose/ç, desenho ou toque é falha/pendência real, não PASS por ELF ou log. Não iniciar session manager, instalar pacotes com --nodeps, testar rotação em outro seat ou acionar o display automaticamente.

### Closure medida (metadados reais, sem instalar)

Dois planos completos de `pacman -Sp` em banco local *vazio*, mesma arquitetura aarch64, perfil 0.1.0-5/runtime 0.1.0-3 e snapshots core/extra/alarm. As listas em [stock.txt](closure/stock.txt) e [rodin.txt](closure/rodin.txt) registram repositório, pacote, versão e **bytes do arquivo comprimido**. São planos de um rootfs vazio, não downloads necessários sobre o Arch já instalado.

| Escolha explícita | Pacotes | Bytes de arquivos |
|---|---:|---:|
| Mesa e libglvnd stock | 179 | 204573385 |
| mesa-kbase-provider + rodin-libglvnd | 174 | 152095703 |

Diferença **52.477.682 bytes / 50,05 MiB**. Na segunda resolução saem mesa, llvm-libs, libglvnd, libedit, libxxf86vm, lm_sensors e spirv-tools stock; entram mesa-kbase-provider e rodin-libglvnd. O índice temporário foi produzido por repo-add dos dois pacotes Sxmo e das duas receitas GPU já existentes no repo. Fonte real libglvnd oficial SHA `15c792ef5fa3c937693f8a581f8ced9d9b60710a4fa61bdaa5e5a16b434bee6b`. Só na cópia de bancada de rodin-libglvnd usamos cp sem preservar *ownership* porque o fakeroot restrito não permite chown; o solver consultou seus campos de dependências/provides reais e os arquivos upstream, não um provedor virtual inventado. Não foram executados scripts de instalação nem baixados os 173/178 pacotes.

Snapshot SHA-256: core `9461522e9f0ef73c956673134f28b7335dea6cf97f45efbb99674e2ac82c22fe`, extra `b05e8406c9bccd1b49f64c1eb630afa8a660d97a56001a7f39b0ba58a2d71595`, alarm `b6b07e8ade4c16762a2e69a925027faf44a0734115eca9e79428bf9cd721720a`. Fonte: [espelho ALARM, aarch64](https://de3.mirror.archlinuxarm.org/aarch64/). Compare as receitas [mesa-kbase-provider](../mesa-kbase-provider/README.md) e [rodin-libglvnd](../rodin-libglvnd/PKGBUILD). Um pacote que fornece mesa/GBM **não garante** que os arquivos dinâmicos em /opt/mesa-kbase, seus símbolos/ABI ou a sessão gráfica estão funcionais **no aparelho**. Esse é o próximo gate. Não remova mesa do sistema para replicar uma simulação.

O perfil -4 reaproveita diretamente native_identity/boot_epoch do produtor compartilhado para admitir o DT genérico mediatek,MT6899 apenas na coorte nativa comprovada; o SoC por si só não basta. O teste integrado executa a função verdadeira sobre a fixture do contrato e recusa o tag de outro boot. Runtime -3 permanece byte-idêntico. Perfil -3 substituído por -4; sem alteração DSI.

Perfil -5 (runtime -3 inalterado) acrescenta dependência nominal rodin-host-capabilities>=0.1.0; a closure de pacote inclui o produtor único, não precisa staging manual extra. O gate genérico e os indicadores continuam fail-closed.
