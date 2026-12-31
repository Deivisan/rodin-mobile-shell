# Rodin · lote 1 de shells e aplicações

Candidato de integração para revisão, **não é uma imagem para flash nem um
instalador**. Os sete PRs partiam de bases diferentes do DeiVão: empilhar só o
último patch de cada um perde peças; aplicar a série e os PRs individuais duplica
mudanças. Este lote preserva os pais Git completos. Nenhum app, serviço, kernel,
slot, nem perfil de quem já usa o desktop é modificado pelo PR.

## O que revisar uma vez

Base: [7ae2bc30](https://github.com/Deivisan/rodin-mobile-shell/commit/7ae2bc30018742489e42827f25876ace33a1e0d5).
Contrato comum: [4d753322](https://github.com/Deivisan/rodin-mobile-shell/commit/4d7533226026ce39920d0e8d9b225347a771b4ba).
Receita do pacote comum [#133](https://github.com/Deivisan/rodin-mobile-shell/pull/133), descendente do contrato: [6cc29a6a](https://github.com/Deivisan/rodin-mobile-shell/commit/6cc29a6a9f0d1b18038077aa158bba66a2f6cbee).
A árvore de fontes resultante, **antes deste caderno e do verificador**, é
`f41ace1ea02157033a877ead00cb5fac82b806e4`. Atualizações posteriores nos PRs de origem não entram neste snapshot por conta própria.

| Revisão | Perfil | Base do recorte | Ponta incluída |
|---|---|---|---|
| [#76](https://github.com/Deivisan/rodin-mobile-shell/pull/76) | Omarchy / Hyprland | `f15347af` | [eef04752](https://github.com/Deivisan/rodin-mobile-shell/commit/eef047526d18df644509294cb4da592cb7b25af6) |
| [#81](https://github.com/Deivisan/rodin-mobile-shell/pull/81) | KDE / Plasma Mobile | `af904ae5` | [1ae8169b](https://github.com/Deivisan/rodin-mobile-shell/commit/1ae8169b398b9a89d37a4b91f6ca57d4d23b3745) |
| [#82](https://github.com/Deivisan/rodin-mobile-shell/pull/82) | GNOME | `9d83b14c` | [8caaf5a3](https://github.com/Deivisan/rodin-mobile-shell/commit/8caaf5a35767bd812a97a04070c18a6500fa71bd) |
| [#83](https://github.com/Deivisan/rodin-mobile-shell/pull/83) | Phosh | `78f5d59a` | [64b7b596](https://github.com/Deivisan/rodin-mobile-shell/commit/64b7b596ed15d86e812df8d2693722c307e2c16e) |
| [#93](https://github.com/Deivisan/rodin-mobile-shell/pull/93) | VLC | `9e045f50` | [6890865d](https://github.com/Deivisan/rodin-mobile-shell/commit/6890865d040a76dcc79e566bc72bc28ac08011dd) |
| [#94](https://github.com/Deivisan/rodin-mobile-shell/pull/94) | Glacier / Nemo | `8720011c` | [771d64d0](https://github.com/Deivisan/rodin-mobile-shell/commit/771d64d0bcf70f83f4fb0270595261f8133171f6) |
| [#96](https://github.com/Deivisan/rodin-mobile-shell/pull/96) | Waydroid | `82647192` | [942d932b](https://github.com/Deivisan/rodin-mobile-shell/commit/942d932ba1fd9c724f68113ff73ebe841cc3fc4c) |

**GNOME.** O pai escolhido para #82 inclui seu descendente [#129](https://github.com/Deivisan/rodin-mobile-shell/pull/129), que impede uma escrita passiva no dconf ao filtrar pastas na gaveta. O estado original anterior a esse reparo não é o pin do lote.

**DCO do KDE.** O pai de integração [1ae8169b](https://github.com/Deivisan/rodin-mobile-shell/commit/1ae8169b398b9a89d37a4b91f6ca57d4d23b3745) é um atestado sem alteração de árvore após
o HEAD de #81 (`9cf89b99`). O ancestral `6bf1768b` contém as mudanças MIME,
mas a mensagem original enviada ao GitHub saiu sem trailer. O próprio autor
atestou a igualdade com `95d8ac95` (patch-id `a9cf91dc6bfb72234fc2d62d3ca6fd54d8427179`).
Isso não reescreve o commit nem supõe que um verificador DCO que exija o trailer
no ancestral aceitará o lote. Nesse caso, o merge permanece bloqueado.

Para verificar a ancestralidade a partir do HEAD desta branch, sem modificar
ou instalar arquivos: `git merge-base --is-ancestor PIN HEAD` para cada ponta
e para o contrato. O resultado esperado é código 0. O commit de integração
tem nove pais: main, a receita #133 sobre o contrato e os sete integradores; o commit seguinte
acrescenta apenas este caderno e o verificador.

As 21 combinações de pares passaram pelo Git sem conflito de conteúdo; os
deltas **base de cada PR → ponta** não editam o mesmo caminho entre lanes.
Integrar em ordem normal e reversa deu a mesma árvore. Isso não garante que as
dependências, plugins ou sessões instaladas são intercambiáveis.

## Integração onde os perfis realmente se encontram

- **Fornecedor de capacidades.** Empacotar o staging de
  `hardware/rodin/stage.sh` em raiz temporária vazia: instala o produtor comum
  em `/usr/share/rodin-host-capabilities/`, usado por Omarchy e Glacier.
  GNOME mantém sua cópia privada, com SHA idêntica para exportador, apresentação
  e catálogo. O lote oferece o staging, não instala um pacote global nem inicia daemon. O pacote `rodin-host-capabilities` deve ser o **único dono global** dos arquivos nesse prefixo; um bundle independente de Phosh pode carregá-los apenas no seu estágio privado. Os três consumidores interpretam, conforme o caso,
  `display.brightness_read`, `power.battery_level` e `wifi.link`; sem leitura atual
  o estado é desconhecido, não 0%, desligado ou botão de escrita autorizado.
  Arquivo ALPM `rodin-host-capabilities-0.1.0-1-any.pkg.tar.zst`,
  SHA-256 `40734ff5796763e44e6ff467f1fc928ebb87076634b5652c004863238a5b651f`:
  11 arquivos do estágio comparados byte a byte. Os extras são os três
  metadados ALPM e NOTICE interno, não um daemon. A declaração
  `LicenseRef-Rodin-project-internal` não autoriza reempacotar tudo como MIT.
- **Cuidado específico R30.** A [evidência contemporânea do kernel #634](https://github.com/Deivisan/arch-linux-rodin/pull/634) registrou panic até com a leitura de `/sys/class/mi_display/disp-DSI-0` (NULL em `mtk_drm_is_idle`). Os perfis não devem enumerar nem ler essa classe, mesmo com intenção diagnóstica. O gate também procura referências ao caminho vendor no código do lote, sem abrir sysfs do aparelho. A sessão R30 registrou KMS atomic em DSI 1220×2712@60, 120/120 flips em ~2 s (60,18 fps); não é prova óptica destes sete candidatos nem KWin em DRM direto.
- **Geometria.** As coordenadas `[571,0,649,102]` são o envelope de reserva do
  overlay Android para 1220×2712 nativos. Não é o diâmetro medido da lente.
  Não aplicar o furo a um monitor virtual, espelhado ou a uma saída não comprovada.
- **Aplicativos.** Para o VLC comum, preservar o ID `vlc.desktop` mas compor a
  camada Qt e os plugins de **mesma ABI** em staging próprio. Não misturar
  plugins de VLC, bibliotecas Qt, Mutter/KWin, Nemo/Glacier ou do container
  Android entre os runtimes. GNOME Settings Rodin declara conflito com o pacote
  stock: construir camada/raiz separada, não sobrepor instalação em uso. Os
  seletores de apps não autorizam remover ferramentas de manutenção no host.
- **Origem e licenças.** Omarchy carrega a atribuição e o MIT da parte userspace
  do doador; GNOME Settings preserva a atribuição do PKGBUILD e declara
  GPL-2.0-or-later. Glacier copia COPYING.BSD e COPYING.MIT ao diretório de
  artefatos: distribuí-los com o tar, não soltar o tar sem avisos. O Glacier é
  open source do Nemo **e não** a Home proprietária do Sailfish nem AppSupport.
  O lote não oferece licença universal para upstreams, modelos, firmware ou
  blobs e não inclui bibliotecas ELF, ROM ou imagem Android no diferencial.
  A chave ASCII do OBS é pública e a assinatura do repositório não é uma chave
  privada. O clipe A/V curto é sintético (pulso de teste, não música).

## Galeria preservada sem duplicar imagens

A [galeria em d97ec1f](https://github.com/Deivisan/rodin-mobile-shell/blob/d97ec1f3c26680a74804c6595a8ab270343a22ca/docs/GALERIA-RODIN-2026-12-31.md)
fica na branch documental. As correções [#1, #2 e #44 em 575998a](https://github.com/Deivisan/rodin-mobile-shell/commit/575998a)
já distinguem a prova das 129 capturas históricas virtuais, Plasma no painel
sob llvmpipe e a sessão posterior com Mali. Uma foto de Wine/Lipstick/VLC
não amplia a aceitação de uma ferramenta para a pilha inteira. [#128](https://github.com/Deivisan/rodin-mobile-shell/pull/128) corrige as legendas Sobre/Konsole de #42 na própria galeria. O diretório de 130 assets dessa
branch não foi duplicado. #45 (integração/P0) e #54 (cutout comum em DSI)
continuam pendentes de prova; nenhum fechamento automático neste lote.

## Evidência e o próximo teste que decide

| Frente | O que o lote checou fora do aparelho | O que ainda decide no POCO |
|---|---|---|
| Contrato | Produtor staged de duas formas, três SHA idênticos, IDs sem duplicidade, envelope e leituras sintéticas (zero válido, ausência e associação). | Conferir coorte, epoch e saída reais; comparar BMS e associação no mesmo boot. |
| Omarchy | Staging real, 20/20 arquivos QML compilados e 41/41 testes do perfil; a mesma coorte, mesmo com DT MT6899 genérico, alimenta Sobre e recorte. | Shell completo em DSI; toque, área segura e retorno ao app. |
| KDE | Helper com HOME isolado; Konsole pinado, Settings sem chrome; ver a evidência atualizada do Folio na revisão de origem. | Pacotes ARM64 da revisão, confirmar Folio/drawer e abrir as janelas na mesma sessão. |
| GNOME | Layout, coleta e gate de sessão com entradas válidas e negativas; distinguir fonte, escala e sessão. | Construir a revisão efetiva; validar em DSI a escala anunciada, gaveta, teclado e apps. |
| Phosh | XDG 6/6 em HOME descartável; presença de rádio via GObject; contraste do fundo em três larguras. | Bundle ARM64 exato, bloqueio/PAM/teclado e cutout real. |
| VLC | Perfil de menu 10/10, mídia FFmpeg 4/4; nenhum áudio foi tocado. | O mesmo vídeo precisa aparecer na tela e soar no roteamento/sink reais. |
| Glacier | Compatibilidade com produtor de hardware; correção de identificação e catálogo com fixtures na revisão de origem. | Build completo da revisão, abrindo 2 janelas de verdade; capas, toque, tela e retorno. |
| Waydroid | 10 testes de leitura do estado do guest e 2 imports isolados de módulos Python. | Build Android/Soong e app Android realmente visível/interativo na sessão; init, canária ou propriedade avulsa não equivalem ao aceite. |

Para repetir a cola entre os perfis em um clone com os objetos pinados:
`python3 tools/check-shells-lote1-contract.py`. O teste faz dois stages em
diretórios temporários, usa fixture do produtor e não faz upload/download nem
aciona os serviços da máquina. Os testes de execução dos apps de cada PR
complementam o gate, não são substituídos por ele.

**Sequência de validação:** separar root e prefixo de cada pacote ARM64,
gerar manifesto com SHA e dependências, iniciar **uma** sessão selecionada
com rollback disponível, registrar compositor/backend/output/escala e abrir as
quatro famílias de apps curadas (navegador, OpenCode, Telegram, VLC). Só então
atribuir aceite físico ao perfil observado. Não trocar de kernel ou Android para
validar UI. Lomiri, Sxmo, Catacomb e Niri não estão neste primeiro lote.


### Recibo do snapshot

Na árvore de fontes `f41ace1ea02157033a877ead00cb5fac82b806e4`: **18/18 grupos de testes locais passaram**. Isso inclui as 28 verificações do produtor, 41 do Omarchy, 17 do GNOME mais 6 de geometria e seu teste de persistência, os probes de KDE/Phosh, 10+4 de VLC e 10+2 de Waydroid. O C++ de estado do Glacier passou 7/7 e o teste de cartões 9/9 em Qt 6.12.1 offscreen com compositor simulado. As contagens somam escopos distintos; não são um percentual de compatibilidade do telefone.

O diff de fontes inclui **671 arquivos**: 548 textos, 121 PNG e 2 MP4. Não há ELF ou imagem de sistema no diff. Uma varredura dos 935 blobs e das mensagens dos 145 commits alcançáveis da árvore de fontes além de main não encontrou as assinaturas de alta confiança verificadas (chaves privadas comuns, tokens conhecidos e credenciais em URLs). Não é atestado de inexistência de qualquer segredo ou autorização para redistribuir as dependências.
