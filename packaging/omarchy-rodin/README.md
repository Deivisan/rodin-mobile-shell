# Omarchy-Rodin · perfil móvel
Perfil sobre a revisão [3887f8cd](https://github.com/Cube-Oakley/omarchy-mobile/tree/3887f8cd7439cd27974d2e0999fe1da9c1183869/overlay/mobile) e sobre o binário Hyprland/Aquamarine ARM64 **já compilado** no [CI 52900610319](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52900610319). O pacote Arch **omarchy-rodin** é um perfil de fontes e configuração independente de arquitetura. Não é ROM, binário X86, nem novo compilador de compositor. [Três fotos de execução nativa e recibo](../../visual-qa/evidence/omarchy-hyprland-rodin-20261231/profile-v1/).

- Render nativo no Rodin: llvmpipe em monitor virtual, sem anunciar GPU ou DSI. Settings→Aparência visível; gaveta e Home usam lista comum, sem utilitários de desenvolvimento. Não há login, captura de notificações pessoais nem dados de rede.
- Retrato: 390×868 a partir de 1220×2712 / 3,125. Barra superior de 33 pontos, com reserva independente em cada metade, recorte de referência [571,649]×[0,102] em pixels nativos. Sem variável de escala global. No teste, nada foi gravado no painel físico. [Geometria lógica no Qt](https://doc.qt.io/qt-6/highdpi.html); [PanelWindow e exclusiveZone](https://quickshell.org/docs/types/Quickshell/PanelWindow/).
- Fontes: seletor considera a fonte corrente e as escolhas de wallpaper, cartões opacos e legendas de contraste. Relógio 24h e área central protegida. Sem inferir estado a partir de preferências (biometria sem sensor ou serviço ou digitais nunca aparece ativa). AOD/câmera desligados onde o backend não está validado. VPN exige backend **e** cofre. Ditado pt-BR não oferece os modelos ingleses; ASR pt-BR continua indisponível.
- A lista de aplicativos não desinstala pacotes. daily.json baseia-se nos IDs realmente instalados no host; Chrome, Ladybird e OpenCode Dev existem no host, mas não neste runtime descartável. O helper de Home nunca sobrescreve layout existente. Os controles de sistema não viram apps duplicados.
- A captura selecionada não demonstra conexão/troca de Wi-Fi, autenticação, rede móvel, áudio, hardware decode, velocidade de rede, ditado, rotação ou exposição física. Imagens virtuais não testam a câmera. Os arquivos do driver e a partição Android não são tocados.

## Reproduzir sem modificar a sessão
De um checkout normal deste repositório:

    python3 -m unittest discover -s packaging/omarchy-rodin/tests -v
    python3 packaging/omarchy-rodin/prepare.py /caminho/do/omarchy-mobile-na-revisao-fixada /novo/diretorio-omarchy-rodin
    (cd pkgbuilds/omarchy-rodin && ./prepare-source.sh ../.. . && makepkg)

O preparador rejeita destino já existente e verifica cada fonte registrada em sources.json pelo SHA-256 **antes e depois** da série de patches. A saída é um **overlay**, não é para substituir /usr no telefone. Um integrador usa o runtime Quickshell/Hyprland já validado, a disposição de módulos correspondente à revisão e as mudanças rodin.lua no contexto isolado. O teste nativo comparou os arquivos na mesma revisão, mantendo os ganchos IPC de medição apenas no harness. Para rollback, encerre a sessão privada e volte à sessão anterior: nenhum arquivo global foi trocado. Gate físico DSI e Mali pendentes.

### #62 · Ditado pt-BR

O perfil anterior já escondia o download em Settings, mas o teclado ainda abria o
microfone e outros clientes podiam chamar o helper diretamente. Esta revisão
retira o alvo de toque da barra do teclado (as sugestões recuperam a largura),
desativa a captura no Wisp sem desativar a escrita e recusa captura/instalação
antes de iniciar o ambiente do modelo, inclusive pela linha de comando.
`LC_ALL` tem precedência sobre `LC_MESSAGES`, depois `LANG`. A limpeza de
um modelo antigo continua possível. Isso **não implementa ASR português**:
o [helper fixado](https://github.com/Cube-Oakley/omarchy-mobile/blob/3887f8cd7439cd27974d2e0999fe1da9c1183869/overlay/mobile/dictate.py)
seleciona modelos streaming `en`; suporte a síntese de voz não é reconhecimento.

Para testar o comportamento real do helper sem rede, modelo ou microfone:

    RODIN_OMARCHY_UPSTREAM=/checkout/pinado python3 -m unittest discover -s packaging/omarchy-rodin/tests -v

Integração no aparelho pendente: confirmar a área de sugestões, acentos no
teclado, texto em Settings e ausência do microfone no perfil da sessão real.

### #56 · Rede sem promessas ou sondagens desnecessárias

O perfil não tem recibo de modem, de operação Wi-Fi em modo AP nem de VPN com
cofre no Rodin. O cliente Wi-Fi permanece acessível. Em **Rede**, os outros
três itens são informativos, sem interruptor nem editor de senhas; não há
atalhos de VPN/hotspot na cortina. Abrir a cortina e as configurações não
executa esses helpers. O antigo atalho `data` abre Rede sem instanciar a
página que consultaria o modem. Isso não desinstala NetworkManager,
desabilita o rádio ou instala um novo serviço.

Critério para reativar cada controle: recibo de modem e bearer do Rodin, AP
com cliente associado (e coexistência testada separadamente) ou túnel com
transporte/cofre comprovados. Uma interface Wi-Fi presente não é prova de AP.
O teste da suíte reproduz os handlers JS da saída real do preparador com
backends instrumentados; ele não é uma prova de rede, compositor ou painel DSI.

### #43 · Não confundir compilação, compositor e tela física

| Evidência | O que foi executado | Não prova |
|---|---|---|
| `check-qml.py` nesta revisão | Qt 6.8.2 do host, compilação para bytecode das 15 fontes QML pinadas | Imports/plugins em execução, compositor, DSI ou Mali |
| [Galeria do perfil anterior](../../visual-qa/evidence/omarchy-hyprland-rodin-20261231/profile-v1/receipt.json) | Hyprland filho + Aquamarine ARM64 no POCO, parent KWin privado, Wayland virtual 390×868, llvmpipe. Home, gaveta e Aparência | Não é a sessão DSI; não valida toque nem GPU; não retrata a revisão atual |
| Prova da revisão no painel físico | Pendente | Requer sessão no display interno com identidade do compositor/saída, captura e interação real |

O Qt 6.8.2 recusava dois usos de `final` na entrada do compilador, no
throttle do brilho e nos limites de frases do Wisp. Os nomes mudaram sem alterar
o envio do último nível de brilho ou da última frase. Para gerar um recibo novo
com a lista de caminhos compilados, sem instalar nada:

    python3 packaging/omarchy-rodin/check-qml.py /novo/diretorio-omarchy-rodin --compiler /caminho/para/qmlcachegen

Ou defina `RODIN_OMARCHY_UPSTREAM` e `RODIN_QMLCACHEGEN` e execute a suíte
acima. O pacote de perfil não precisa do compilador em tempo de execução.

### #35 · Wi-Fi sem estado obsoleto

Sem adaptador a tela oferece **Atualizar estado**, não uma varredura, e explica
se o adaptador está ausente, o rádio desligado ou não há associação. Com o rádio
e uma interface confirmados é possível buscar redes; só com associação se
habilitam Disconnect e Speed test. DNS/IP/esquecimento exigem o perfil ativo.
A falha de leitura invalida a antiga lista e fecha o teste de velocidade.
O mesmo predicado governa os botões e o despacho, inclusive a rejeição de
callbacks de outra interface ou UUID. Isso não mede a rede nem prova throughput.

### #39 · Uma única lista de apps para Home, gaveta e busca

`daily.json` é a fonte dos IDs usados no layout inicial e na lista QML.
Remover **um** sufixo `.desktop` do arquivo não significa remover outro do ID:
`org.telegram.desktop.desktop` vira `org.telegram.desktop`. A grafia do ID
também se conserva, inclusive `org.ladybird.Ladybird`. Na busca, só o texto
digitado e os rótulos comparados ignoram maiúsculas. Entradas ocultas/sem
comando e aliases redundantes não viram ícones, e uma busca não ressuscita
uma calculadora ausente da gaveta. Nenhum pacote é desinstalado.

O [leitor de desktop entries do Quickshell](https://github.com/quickshell-mirror/quickshell/blob/9b0f339b19057f4731bf3b48293307d7ef241671/src/core/desktopentry.cpp)
usa `completeBaseName()` no nome do arquivo; os [IDs de desktop do freedesktop.org](https://specifications.freedesktop.org/desktop-entry/latest-single/)
também distinguem a identidade do nome apresentado na interface.

### #57 · Modal renderizado no Qt Quick

O seletor não deixa a tela anterior aparecer mesmo durante a animação de
abertura. Um nome longo ocupa no máximo duas linhas, preserva o marcador
**Atual** e fica disponível por inteiro como nome acessível. Tocar fora cancela;
selecionar uma opção dispara apenas uma escolha. O teste usa os dois QML do
perfil preparado (`ChoicePicker.qml`, `MenuOverlay.qml`) em Qt Quick 6.8.2,
backend software/offscreen x86_64, e uma paleta de teste no lugar do tema da
sessão. Nenhum compositor nem display físico do Rodin participa deste ensaio.

[Captura 390×868 do componente de teste em português](evidence/picker-390x868-ptBR.png).
Pontos exercitados: 320×720, 390×868, 444×986, 868×390; leitura do pixel do
scrim, área dos textos, clique externo e evento touch sintético na segunda
opção. Para repetir, exporte `RODIN_QMLTESTRUNNER` com o caminho do
`qmltestrunner` Qt 6, com Qt Quick/Qt Test instalados, além de
`RODIN_OMARCHY_UPSTREAM` e `RODIN_QMLCACHEGEN`, e rode a suíte. Para salvar a
captura, defina `RODIN_MODAL_CAPTURE` como um **novo** destino PNG. Os bytes
dependem da fonte e da versão do Qt; os testes comparam posições e cores, não
um hash global de pixels.

### #58 · A barra reserva o furo somente no painel do Rodin

O monitor virtual da bancada herdava o vazio da câmera do telefone apenas por
ter formato retrato. Agora, no topo da barra, há duas metades contíguas e
altura normal de 32 unidades quando não existe uma exclusão física aplicável.

Para reservar o envelope, o QML precisa da **mesma** saída DSI em três
espaços: placa Rodin identificada por uma entrada NUL-exata no Device Tree,
monitor `DSI-n` ativo do próprio Hyprland com backend DRM direto e modo
nativo 1220×2712, e tela lógica inteira usada pela barra. Espelho (inclusive
quando a DSI é *origem*), outro backend, letterbox, monitor desconhecido,
transformação refletida ou rotação não usam o recorte no topo. Eventos de
geometria/orientação ou reconexão invalidam o recibo; uma consulta antiga
não pode repor a reserva na saída nova. A consulta local é limitada a 2 s,
sem polling e sem alterar modo, entrada, brilho ou hardware.

A cópia [do perfil geométrico](panel-profile.json) é verificada byte a byte
contra [a revisão comum 4d75332](https://github.com/Deivisan/rodin-mobile-shell/blob/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin/panel-profile.json).
O envelope [571,0,649,102) é da integração Android, não uma medição da lente.
A projeção usa largura **e** altura lógicas observadas; por exemplo,
390×867 → [182,0,208,33), sem multiplicar novamente pelo DPR do pai.
A API de referência é o [IPC na revisão exata do Hyprland da bancada](https://github.com/hyprwm/Hyprland/blob/11cbc6c577b84ffb1edf4df3fc5b6128c3ae6947/src/ipc/s1/Commands.cpp#L222-L320).
A prova local executa o handler QML preparado com registros sintéticos; não
afirma que esta sessão controlou a DSI. Confirmar visual/gesto e barras das
outras bordas em rotação continua sendo teste físico.

### #34 · Shade: informação antes de ação

Uma entrada de Wi-Fi, não dois tiles com cores conflitantes. O texto distingue
rádio indisponível/desligado, ligado sem associação, estado de associação
desconhecido e rede associada. Abrir não dispara um scan: **Atualizar** e a
mudança de rádio ficam nos detalhes. Ações são rechecadas no momento da chamada.
O nome do ponto de acesso não vai para o tile da tela inicial.

Brilho é mostrado como **leitura**, sem slider de escrita, somente se o
[exportador compartilhado](https://github.com/Deivisan/rodin-mobile-shell/blob/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin/export.py)
estiver instalado e retornar um valor válido de `display.brightness_read`.
0% é leitura válida; ausência da ferramenta ou do LED não é zero. A chamada
é limitada a 2 s; ao fechar o painel o resultado é descartado. O singleton não
restaura brilho, abre escritor ou inicia brilho automático do Pixel por conta
própria. Escrita no LED exige outro provedor/janela de teste.

O nível configurado do sink PipeWire tem texto quando ALSA/BlueZ é identificado;
sink virtual ou desconhecido não é apresentado como prova de áudio nem ativa
o botão de mute. A leitura de status não chama `set-volume` nem altera o estado
da rota de fones. O helper ainda trata ações deliberadas do usuário. Weather
sem temperatura numérica não produz tile; erro invalida o cache visual.

**Teste de regressão:** o Qt 6.8.2 recusava `MobileStatus.qml:65` do donor
por `final`, palavra reservada. O singleton, QuickToggle e volume.py agora
também têm SHA verificado. 17 arquivos QML preparados passam no qmlcachegen.
O QuickToggle real foi instanciado no Qt Quick/software com 85/92/109
unidades, verificando texto/accessibilidade e bloqueio do clique desabilitado.
Nenhum teste toca rede, LED, som, DSI ou a sessão real do Rodin.

### #40 · Gaveta compacta e contraste da Home

Na bancada Qt Quick a 320 unidades, a gaveta deixava 272 úteis e forçava
cinco colunas: a primeira e a quinta ultrapassavam as bordas. A grade agora
escolhe três, quatro ou cinco colunas conforme o espaço disponível no modo
emoldurado (320/390/444 unidades nos casos testados). A altura de margem
considera **o maior** entre teclado e navegação, em vez de descontá-los duas
vezes. Quando a lista não cabe, há uma régua passiva mesmo antes do primeiro
gesto; ela some quando a busca tem só um resultado. A última fileira e o
rótulo ficam acessíveis até o fim.

[Antes e depois efetivamente renderizados no Qt Quick](evidence/drawer-before-after-320.png):
código da grade extraído do shell preparado, ícones de teste, x86_64
software/offscreen, painel reduzido para representar o teclado. Não é
captura do telefone, sessão completa ou resultado da DSI. Para gerar
novamente use `RODIN_DRAWER_CAPTURE` com destino novo junto das variáveis
Qt da suíte.

O fundo escuro por trás do rótulo na Home **já estava no trabalho de DeiVão**.
Em vez de mexer no papel de parede, o teste renderiza o próprio trecho de
`HomeScreen.qml` sobre branco e mede pixels do fundo e das letras: **12,03:1**
no host Qt 6.8.2 com DejaVu Sans (limite de regressão 4,5:1). Esse número
não caracteriza todos os wallpapers/fontes/painéis. O conteúdo editado pelo
usuário, ordem dos apps e imagens pessoais não são regravados.

### #38 · Aparência acompanha o estado realmente aplicado

O resolvedor do doador admite um papel de parede de fora do catálogo:
`current/background` pode apontar para um arquivo pessoal com **o mesmo
nome** de outro instalado. O seletor antigo procurava apenas o nome e
abria a imagem errada. Agora distingue as fontes, mostra a prévia
vigente com “Atual” e só pede uma troca se a pessoa tocar em outra
opção ainda presente no catálogo. Consultar/tocar o atual não altera
o arquivo, o link nem as preferências. “Cor do tema” indica ausência
de URL, não ausência de nome de arquivo.

A fonte aplicada é reavaliada sempre que a paleta mudar, mesmo depois
que o inventário de fontes tiver terminado. O nome é mostrado na
própria família e, se longo, abrevia antes de encobrir “Atual”. A
bancada usa diretórios e arquivos temporários, o resolvedor real do
pin, o adaptador da galeria e o Qt Quick real para controles/dados;
não é instalação, troca de papel de parede pessoal ou prova no DSI.

### #36 · Biometria sem provedor validado

DeiVão já havia desmarcado a preferência visual sem leitor/digitais. Havia
outro caminho: a página de Segurança ainda era a do Pixel e tentava abrir o
socket do doador a cada 2 s; conectar e receber uma lista era o bastante
para aparentar disponibilidade no POCO. O contrato
[`input.fod`](https://github.com/Deivisan/rodin-mobile-shell/blob/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin/catalog.json)
classifica o leitor nativo como **não verificado**. Preferência, posição do
sensor e toque na tela não comprovam reconhecimento.

O perfil mantém uma página de **Segurança** somente informativa no lugar
da página do Pixel. A navegação não consulta digitais, não abre sockets,
não altera o bloqueio e não solicita PIN. O lockscreen não foi modificado.
Para habilitar no futuro é necessária uma integração real Rodin com
identificação do sensor, inscrição e correspondência via provedor confiável
e aceite do lockscreen. Não registrar credenciais ou amostras em logs.
O controle Qt foi testado em 280–444 unidades lógicas; não é autenticação
nem prova do sensor físico.

### #37 · Tela e cortina concordam sobre o brilho

O helper de Tela do doador usava o **primeiro** dispositivo de
`/sys/class/backlight`. Assim um backlight de notebook podia aparecer como
se fosse o LED do POCO, e o rodapé então prometia ajuste pela cortina e
AOD. O helper agora só lista as saídas de **composição**; a resolução de
uma saída virtual não é atribuída ao painel físico.

Tela e cortina compartilham o mesmo leitor de `display.brightness_read`
no módulo QML: só observa quando há uma superfície interessada naquele
processo. Não inicia sondas no fundo da página de Ajustes. Sem amostra
aceitável (inclusive quando o exportador opcional não está instalado), a
tela diz “Sem leitura”; um 0% válido continua 0%. Não abre escritor, não
altera brilho nem ativa AOD ou câmera pela tecla power.

### #41 · Medição HTTP e ações da sessão

Abrir o diagnóstico não mede a rede. A tela informa destino, custo máximo
aproximado de dados e pede um toque para iniciar. Também na entrada direta
da cortina, a ação precisa de Wi-Fi associado na sessão. É uma medição
HTTP da rota em uso, não ICMP nem prova de velocidade do rádio; VPN pode
alterar o percurso. Ao perder o vínculo, trocar de rede ou sair, o resultado
é invalidado e uma execução ativa é interrompida. Zero medido é **0**;
teste não iniciado, parcial, interrompido ou inválido não aparece como
sucesso. Abrir o menu local não chama adaptador de reboot/bootloader:
sem contrato Rodin validado o menu oferece apenas ações da sessão.

Os JSON da galeria de DeiVão registram **tela aberta**, não tráfego HTTP
ou reinício. `tests/test_measurement.py` usa o componente e o gauge Qt
com o transporte substituído, sem tráfego e sem comandar energia. O
resultado/fechamento de #41 no aparelho exige uma sessão futura autorizada.

### Sobre não é atestado de hardware (#42)

Na sessão normal, o helper consulta o kernel com uname, o nome do sistema em
os-release e, se o produtor comprova a coorte nativa Rodin, modelo e
slot **informado na cmdline** (não é uma consulta ao fastboot). Campos ausentes
ou contraditórios ficam vazios. Não abre o modem nem coleta IMEI/serial.

Na Gallery3, “Rodin virtual QA” e “Arch Linux ARM (isolated runtime)” eram
rótulos do adaptador. O kernel de Sobre vinha do host da captura; o runtime
da imagem e o painel não se inferem dessa string. A receita do Konsole imprimia
dois cabeçalhos **e** chamava `uname -m` e `uname -r`. A nova receita guarda
a saída real dessas duas chamadas em `terminal-uname.txt`; capturas históricas
sem esse recibo não ganham um retroativamente. O relatório compartilhável se
recusa a copiar respostas vazias ou de leitura inválida.

**Correção para o DT real (#58, também #42).** O nome `xiaomi,rodin` é a chave
do perfil geométrico, não um valor garantido do DT ativo. A árvore do aparelho
pode anunciar somente `mediatek,mt6899`. Uma vez por sessão a barra pede ao
mesmo helper do Sobre o resultado do [exportador canônico em
4d75332](https://github.com/Deivisan/rodin-mobile-shell/tree/4d7533226026ce39920d0e8d9b225347a771b4ba/hardware/rodin).
O produtor exige OS, root ext4, PID1, marcador persistente, kernel, coorte e SoC
em conjunto. O consumidor requer identidade completa, epoch do mesmo boot,
recibo de leitura recente e sem ações. Não exige bateria presente ou SKU global.
Sem produtor ou prova, não lê slot nem desenha recorte. Mesmo com prova, a
saída precisa ser DSI/DRM direto; nunca cria um recorte em saída virtual.

### Fonte reproduzível do pacote

A partir de 0.1.0-17, o PKGBUILD consome somente uma distfile local com SHA-256 fixo; não lê o checkout durante o build. Gere-a com o comando acima ou obtenha o srcpkg completo. O [procedimento de reconstrução](../../pkgbuilds/omarchy-rodin/README.md) funciona sem a árvore de desenvolvimento. O conteúdo instalado do perfil continua igual ao -16. Não substitui o runtime Hyprland/Quickshell nem inicia uma sessão.
