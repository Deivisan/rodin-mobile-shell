# Lote 2 — cinco candidatos, uma revisão de integração

Base explícita do PR: contrato compartilhado `4d7533226026ce39920d0e8d9b225347a771b4ba`; primeiro pai de integração #133; main congelado `7ae2bc30018742489e42827f25876ace33a1e0d5`. Revisão 31/12/2026. Preservar os ancestrais exatos de cada PR; os recortes **não são aditivos** a este lote. Não mergear os recortes separadamente depois da integração. Nenhuma autorização de deploy, ativação de compositor ou troca de slot.

| PR / SHA congelado | Fonte e pacote auditado | Compatibilidade / ressalva |
|---|---|---|
| #99 `1014c1123b25ad30547f578ba7d83b54c2cb66dd` | `packaging/lomiri-rodin/`; providers Qt5/Mir em staging privado, provas reais de properties/process/deviceinfo | **Fonte apenas**. QtSensors do build tem provides/conflicts oficial de Qt5 e não entra na transação do host. GSettings-Qt ARM64 também entregue nesta fonte; API28 segue delta separado; ainda faltam QtMir/Mir e DSI. |
| #102 `5a6afcd62cd1fc8bd9e0e509d9a50017bdcc270c` | `pkgbuilds/sxmo-rodin{,-runtime}/`; perfil 0.1.0-5, runtime 0.1.0-3; oito ELF ARM64 | Mesmo DSI para Goodix, escala3, rotação, OSK. 180° → barra na borda livre. D-Bus privado. Status só com produtor comum e evidência atual; externo/desconhecido não ganha valores. Generic DT só com native_identity/boot_epoch. |
| #116 `48eca5eee97021d0a7804d21b2d9f480675c74a4` | `profiles/catacomb-rodin/`; 0.1.0-6 ARM64, wvkbd-rodinbr 0.21.1-1, Catacomb 1.7.1-2/tzompantli 1.3.1-2 autenticados | Requer providers e seat declarados; usa produtor compartilhado; escala3,125 e modo/regras próprios. O OSK é /usr/bin/wvkbd-rodinbr, diferente do wvkbd-mobintl. |
| #120 `77ffc7d96324e4ec324d6dd49d96466eaa8ad9c6` | `pkgbuilds/niri-rodin/`; 26.12-3 ARM64 | Cópias do perfil/identidade comuns pinadas pela receita; generic MT6899 só na coorte comprovada; Squeekboard próprio do seat. Apps opcionais ausentes não bloqueiam a gaveta. |
| #125 `52fb474512eb1be6c02c1d1d98ea425d65abe319` | `pkgbuilds/cage-rodin-probe/`; 0.1.0-3 ARM64 | Kiosk/controle óptico de diagnóstico, **não shell**. Só abre DRM em VT local autorizada; identidade generic DT canônica; modo ativo e callbacks sem inferir scanout/FPS. |

## Integração estática e transação de dependências

O [inventário de pacotes](package-audit.json) contém SHA-256, campos .PKGINFO e paths não-diretório de onze arquivos reais (sete locais de perfil/runtime/teclado/diagnóstico, dois fornecedores gráficos da receita pré-existente e dois upstreams Catacomb autenticados). Nenhum path de payload conflitou ao comparar os **55 pares**. Não significa que os demais 282 arquivos de pacote da closure foram extraídos ou se conheça a base instalada. Os dois OSKs nunca rodam simultaneamente; iniciar uma sessão por vez.

O [plano real ALPM](closure-aarch64.txt) é somente `pacman -Sp --print-format '%r %n %v %s'` em DB local *estéril* ARM64, rolando os índices pinados core/extra/alarm mais catacomb e um índice local criado a partir dos arquivos reais de pacote e das duas receitas GPU existentes. Seleção explícita dos fornecedores: rodin-libglvnd, mesa-kbase-provider, sxmo-rodin, catacomb-rodin, niri-rodin, cage-rodin-probe. Resolve **293 pacotes / 238.647.096 bytes comprimidos**, sem selecionar por nome real `mesa`, `mesa-amber`, `libglvnd` ou `llvm-libs` stock. Sem baixar/installar essa closure, sem afirmar espaço incremental, sem conferir DSO em /opt/mesa-kbase do telefone. Quando não incluímos o repo Catacomb, a resolução corretamente falhou nas duas dependências upstream; não inventamos provides. A prova de assinatura/hash dos dois upstreams está em #116. O reempacotamento de bancada de rodin-libglvnd usou cp sem preservar ownership por limitação fakeroot; não distribuído, só metadata e inventário. Lomiri não é parte da closure.

O pacote compartilhado **#133** `6cc29a6a9f0d1b18038077aa158bba66a2f6cbee`, rodin-host-capabilities 0.1.0-1 any, é um ancestral comum a ambos os lotes. Seu payload reproduz o stage.sh do contrato (sem alterações nos arquivos), 28/28 testes upstream, dois builds idênticos SHA 40734ff5796763e44e6ff467f1fc928ebb87076634b5652c004863238a5b651f. É o único dono ALPM de `/usr/share/rodin-host-capabilities/`. Sxmo, Cage e Catacomb agora dependem nominalmente do pacote; a resolução conjunta o selecionou automaticamente. Sem produtor/evidência em runtime, ocultam-se indicadores ou recusa-se DT genérico. Niri **não lê o status central**: sua cópia privada da função de identidade continua pinada/byte-exata (não há segundo dono do path compartilhado), logo não tem dependência inútil. Não há serviço ou efeito automático de instalação, nem leitura de mi_display/disp-DSI.

| Índice | SHA-256 |
|---|---|
| ALARM core | `9461522e9f0ef73c956673134f28b7335dea6cf97f45efbb99674e2ac82c22fe` |
| ALARM extra | `b05e8406c9bccd1b49f64c1eb630afa8a660d97a56001a7f39b0ba58a2d71595` |
| ALARM alarm | `b6b07e8ade4c16762a2e69a925027faf44a0734115eca9e79428bf9cd721720a` |
| Catacomb | `a02a3d21404e7a57063bd1dc35bfa92bcc1c6a92a5a68179fa04034f503ec65c` |

## Licenciamento e promoção

- Sxmo distribui fontes referenciadas com commits imutáveis, patches downstream AGPL-3.0, licenças upstream AGPL/GPL/MIT e os avisos de módulos Go e toolchain no runtime; os arquivos correspondentes devem acompanhar eventual release público. A licença do código Go/stdlib auditada é BSD; manter todos os textos e os notices incluídos no arquivo, não assumir que um único rótulo do PKGBUILD cubra cada módulo. Sem musica, firmware, ou credenciais.
- Catacomb perfil MIT, wvkbd-rodinbr GPL/MIT; o inventário -1 registra COPYING_WESTON junto ao binário. A licença e o notice completos upstream do teclado permanecem nos sources fixados; incluir LICENSE/COPYING upstream no próximo pacote distribuível antes de publicar release binário externo. Gate comunicado ao responsável; não modificar o PR alheio.
- Niri perfil GPL-3.0-or-later; não embute compositor, GTK ou Squeekboard. Cage marcador MIT; inclui o aviso do protocolo xdg-shell gerado e não empacota Cage/wlroots. Lomiri é fonte/build/staging com licenças upstream e Qt5 provider confinado; nenhum tar staging deve ser tratado como pacote ARM64 distribuível de shell completo.
- Este lote integra fonte e recibos, não faz release de binários não assinados. Checksums provam identidade do arquivo, não confiança universal de assinatura ou ambiente.

## Aceite de uma sessão de hardware por vez

Primeiro confirmar coorte/provedor kbase/DSO exatos, saída real e seat autorizado. Executar um login de cada vez, nunca tomar DRM master de outra sessão nem alterar greeter. No mesmo login físico: registrar a caixa lógica/projeção do recorte, screenshot OLED por evidência do usuário, quatro gestos, gaveta e edição de texto em app normal (não terminal), verificar queda do produtor e limpar indicador antigo. Cage só se precisar isolar VLC/Qt/DSI. Lomiri aguarda closure de QtMir/Mir e build de usuáriospace completo; Waydroid #96 e VLC #93 continuam gates separados.

Os testes deste lote são offline, sem execução física/Android, sem reinício, flash ou slot. O teste headless anterior foi impedido por AF_UNIX; não contornado nem contado como DSI. Não fechar issues que exigem aceite físico.

O #634 upstream registrou 120/120 atomic flips (~60 Hz em 2 s) no card físico, sem prova óptica. Registrou também panic ao ler mi_display/disp-DSI; não usar esse sysfs para capturas ou preflights. Nenhum dos novos gates exige essa leitura.

Revisão combinada: 21 pares de merge-tree sem conflito; árvore dos componentes antes dos recibos `cb8f7adf798402d81d70295643e1e23280327b28`. Testes pós-composição local: contrato 28, Sxmo 7+10, Cage 9+1C, Niri 7, Catacomb 20 = **82 checks** (81 Python + 1 C). Os testes de cada lane já relatados separadamente não foram somados novamente.
