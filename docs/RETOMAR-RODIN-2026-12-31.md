# Rodin — checkpoint de retomada (31/12/2026)

**Corte: 00:05 BRT (03:05 UTC).** Sessão de desenvolvimento de interfaces móveis, jogos e empacotamento para o POCO X7 Pro. Este arquivo registra **o que foi executado, o que só foi preparado e o próximo discriminante**. Os números da galeria não são percentuais do port.

## Regras de continuidade

- Alvo: Arch Linux ARM nativo no Rodin MT6899, kernel .166. Android B permanece separado. O projeto `android-temp` ArchLinux 0.1 é um chroot com Android/root e não herda os resultados do port nativo.
- Público inicial explicitamente restrito a aparelhos com bootloader já desbloqueado e root. O método comprovado de reparticionar userdata ainda foi destrutivo; não oferecer instalação sem formatação como pronta.
- **PC e CI compilam/preparam. Provas visuais e funcionais do port são executadas no Rodin real**, inclusive quando a saída é virtual. Não usar QEMU/PC como nova prova do telefone.
- OpenCode/ArchRodinPC cuida dos drivers. Use worktrees e branches separadas, confira `AGENTS.md` e skills, coordene o `rodin-bus`, use a rota ECM pinada documentada e não trabalhe no Moonstone. Não sobrescreva Mesa, kernel, firmware, Android, partições ou sessão de outro agente. Reboot/flash são fora deste lote.
- Usuário autorizou sessões gráficas independentes em paralelo, e mudança reversível da tela física para Plasma. Roteiro DSI exige rollback de foco/DPMS e verificação de sessão. O teto de ensaio do SoC autorizado é 90 °C; isso não valida a proteção térmica do kernel. Preservar BMS, supervisão, limites de bateria e detecção de falhas; nada de stress de GPU sem validação.
- Distinguir **PASS físico**, **PASS nativo virtual/software**, **PASS offline**, **FAIL**, **BLOCKED**, **NOT_TESTED**. Não repetir gates com o mesmo SHA/ambiente. Commit com sign-off, hashes, comandos e limitações. Não publicar segredos ou conteúdo proprietário sem direito.
- Galeria pública: apenas capturas selecionadas e reais do Rodin, maior parte escura, em miniaturas lado a lado; jogos com HUD real de FPS/frametime, renderer e resolução.

## 1. O que está disponível para consultar

[Galeria viva no GitHub](GALERIA-RODIN-2026-12-31.md), commit `9f99105d5b73d0d906619f24904a393a4858ab06`: **129 imagens de interfaces (121 escuras, 8 claras) + 3 de jogos**. As imagens antigas do PC foram removidas da galeria atual.

| Frente | Evidência | Estado e próximo passo |
|---|---|---|
| Plasma Mobile 6.8.4 | [35 capturas originais, 32 selecionadas](https://github.com/Deivisan/rodin-mobile-shell/blob/62355ef75094092764a138727c63df02ae587e10/docs/plasma-mobile-native-20261231.md) | PASS ARM64 nativo por software; Settings, apps, teclado abre/fecha, Dolphin/Konsole empilhados por quick tile. Gestos e DSI independente não aprovados. |
| GNOME Mobile 51.2.mobile.27 | [34 capturas, 31 selecionadas](https://github.com/Deivisan/rodin-mobile-shell/blob/8f8a349e9a86c66880659625262fe0ec042e03ed/docs/gnome-mobile-51-monitor-virtual.md) | PASS nativo virtual: recentes, grade, swipe de notificações/quick settings, arraste para Console/Nautilus top-bottom. Resize granular falhou; toque físico, Mali e DSI pendentes. |
| Phosh 0.59.0 | [32 capturas, 30 selecionadas](https://github.com/Deivisan/rodin-mobile-shell/blob/cc7616025f4fc92feba8a5bc4441f7430141861b/visual-qa/phosh-rodin-native/GALERIA.md) | PASS nativo Phoc pixman, Home, Settings, notificações, Files, teclado, recentes. PIN é UI de teste, não prova de autenticação; split vertical não demonstrado. |
| Omarchy Mobile | [36 capturas selecionadas](https://github.com/Deivisan/rodin-mobile-shell/tree/00247cdd08ef51ef810e8f4508332136c9de4299/visual-qa/evidence/omarchy-mobile-rodin-gallery3) | PASS **parcial** QML/Quickshell sobre KWin: Home/widgets, gaveta, busca, controles, Settings, temas e split KWin. Hyprland 0.57.2 falhou em CBackend::create; não chamar de Omarchy completo. |
| Hardware comum | [Catálogo de 53 capacidades e guia](https://github.com/Deivisan/rodin-mobile-shell/blob/83bb69e4f7c43215d767988eefad380221b330cc/docs/adaptacao-hardware-rodin.md) | 14 testes originais; o novo exportador lê a coorte real e tem 22 testes aprovados em fixture, publicação/integração física pendentes no corte. Não aceitar carga falsa, sink dummy, 26 MHz falsos, nó M2M como câmera. |
| GPU | [Auditoria Mali e candidatos](https://github.com/Deivisan/rodin-mobile-shell/blob/231d660330568ae1dd8246d34f97db324b8a7499/docs/mali-g720-auditoria-2026-12-31.md) | Panfrost GL/GLES 3.1 e PanVK Vulkan 1.4 com prova física delimitada; sem CTS/conformidade ampla, DVFS/busy, térmica ou HWDEC completos. Alhkxsj/Mesa e Zenithblue são referências experimentais, não substituições prontas. |
| Emulação PSP/GBA | [Jogo, HUD, relatório e CSV](https://github.com/Deivisan/Rodin-Benchmarks/blob/5d5abb351aaa6e2f0a87bbdcb32efbf0bf63ff75/gaming/evidence/native/README.md) | Sky Hopper MIT no PPSSPP 1.20.4, gameplay/placar PASS, HUD 58 FPS instantâneos, llvmpipe 480×272. 45 intervalos de commits Wayland em 0,831 s, p50 16,12/p95 31,98 ms; não FPS sustentado, Mali ou apresentação DSI. mGBA canário PASS; Snes9x instalado/loader, jogo não testado. |
| Bancada multiplataforma | [Rodin-Benchmarks / gaming](https://github.com/Deivisan/Rodin-Benchmarks/tree/274b49357e01733f04d888426bea9e7f255d226c/gaming) | EBOOT PSP original reproduzível, 14 testes; manifestos para Android, Termux, Arch chroot e Arch nativo, Vulkan/GL, Dolphin/PS2/Switch, Wine/Box64/FEX/DXVK/VKD3D. Fixar workload, versão, renderer, backend, resolução, duração, temperatura e modo antes de comparar. |
| Android/Waydroid | [Captura de FPS STK preparada](https://github.com/Deivisan/rodin-mobile-shell/blob/e547b2b97cb07d1b90a04066577e40c2f969b0b0/research/waydroid-stk-benchmark.md); [boot e patch](https://github.com/Deivisan/rodin-mobile-shell/blob/5adc11be985a658551a1a4dc3bc0a212e2385b06/visual-qa/waydroid-native/README.md) | Binder/memfd/LXC e `/init` Android 13 oficial como PID1 PASS parcial no Rodin. Init aborta ao criar nós kmsg/random na sandbox; pré-criar retorna EEXIST. Nada de launcher, APK ou FPS. Imagens oficiais preservadas; patch userspace opt-in revisado, Soong não compilado. STK 1.5 mesmo APK/replay, sem rodar. |
| Sailfish OS | [Prova Lipstick e 20 testes](https://github.com/Deivisan/rodin-mobile-shell/blob/1e25db4d040864c230b8e9d443e56673f6b14313/research/sailfish-rodin.md) | PASS frame real **do exemplo aberto** Lipstick/Qt5.6.3 em EGL softpipe/CPU privado, 240×400. Wayland roundtrip; não Home Jolla, nem boot Sailfish completo. [PNG diagnóstico](https://github.com/Deivisan/rodin-mobile-shell/blob/1e25db4d040864c230b8e9d443e56673f6b14313/research/sailfish-native/native-lipstick-test-frame.png). Official Home/Settings/Silica exigem aquisição/uso autorizados, [EULA](https://jolla.com/sailfish-eula); não redistribuir. |
| Instalador nativo Lite/Full | [CLI read-only e 9 testes](https://github.com/Deivisan/arch-linux-rodin/blob/a4f7e6cafeec4baad14f0f7843a20fc660a0dcc7/lab/rodin-install-plan/README.md) | Planner de extents/slots/grupo/reserva OTA; não executa comandos de escrita. 11 GiB menos 4,5 GiB só é folga bruta hipotética, fastbootd não encolhe userdata, metadados super afetam todos os slots. Live USB histórico .143 root temporário, .166/OTG não comprovados. Full modular 8 blobs encontrados e SHA verificados, 2.386.815.745 bytes de transporte (não tamanho instalado). ABI de base, licenças, login e imagem combinada pendentes. |

## 2. Builds experimentais e retomada

| Build | Execução | O que falta |
|---|---|---|
| KWin 6.8.4 opt-in LINEAR udmabuf | [CI v2 52890062671](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52890062671), commit 089650a | v1 52887404307 compilou mas gate ABI rejeitou (14 exports WEAK + dependência transitiva); v2 usa flags da distribuição. **Em compilação no corte**. Gate/rollback [checkpoint 56221a0](https://github.com/Deivisan/rodin-mobile-shell/blob/56221a0/docs/kwin-native-linear-fallback-20261231.md). Após PASS real de ABI, montar camada RO isolada, tentativa DSI fullscreen nested controlada, sem substituir KWin/Mesa global; retorno exato foco/DPMS. |
| Hyprland + Aquamarine | [CI 52890187492](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52890187492), patches 52d20c2 / gate [b926cc6](https://github.com/Deivisan/rodin-mobile-shell/tree/b926cc60c452e9bcf5be3fe9dc510296753e97dc/packaging/omarchy-native) | **Em compilação**. Canário EGL/GLES3.2 surfaceless + udmabuf pixels PASS nativo. Software allocator opt-in usa memfd/udmabuf + wl_shm ao pai. Validar ELF/ABI, depois Hyprland filho com monitor e Dolphin e screenshot KWin, sem Mali/DSI. |
| PanVK experimental isolado | [CI 52890179532](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52890179532), DCO 4c89000 | **Compilou/linkou, pós-link gate FAIL** no corte; não instalar. Corrigir recibo do verificador, investigar warning CSF e distinguir probes de presença vs alteração GED. Cortado powerd/governor/OPP no código; nenhuma execução no Rodin. API atual declarada no manifesto 1.4.363, candidata 1.4.352; não é upgrade numérico. |

### Pré-condição gráfica já aplicada no Rodin

[Umbriel single-pixel-buffer — recibo real](https://github.com/Deivisan/rodin-mobile-shell/blob/lab/umbriel-single-pixel-buffer-20261231/research/umbriel-single-pixel-buffer.md), branch `3f618af`: build `8745d3717dd7` SHA `7271568cb2393c8633679e905f848987dbb67b2405f08c389fafffc4412c5daf`, instalado com rollback; global `wp_single_pixel_buffer_manager_v1` v1 confirmado. Noctalia, OSK e duas saídas preservadas. **Não repetir esse gate sem mudança de build.**

[Canário real parent import](https://github.com/Deivisan/rodin-mobile-shell/blob/266c0f7396d73ef3c27bce0ae65c13d819c6ce5f/docs/kwin-native-linear-fallback-20261231.md): AR24 e XR24, LINEAR explícito, 64×64, CREATED assíncrono. Sem superfície/DSI/GPU scanout. O KWin exige RenderDevice compatível com dev_t Card0; o Rodin não expõe renderD. Patch restringe fallback aos formatos corretos e desativa direct scanout; não comprova DSI até execução.

## 3. Workers ativos no corte e seu próximo passo

| Missão | Situação | Próxima ação |
|---|---|---|
| Instalador e Full (Astra 6.2 Ultra) | Planner publicado; SHA dos 8 blobs verificado | Builder modular, inventário de conflitos/ABI, sessão/login, licenças e teste sintético. Não publicar imagem ainda não autorizada. |
| Emuladores modernos e Wine (Astra 6.2 Ultra) | Dolphin/Play! ARM64 assinados; ELF PS2 original preparado | Loader/execução nativa por software, depois workload com HUD válido; Wine/Box64/DXVK e demais lanes ainda pendentes. |
| Contrato dos shells (Astra 6.2 Ultra) | 22 testes do exporter/fixtures aprovados | Publicar adapter read-only Noctalia e exemplos; integrar/testar cada shell sem inferir hardware inexistente. |
| PanVK candidato (Astra 6.2 Ultra) | ELF ARM64 linkado; verificador pós-link falhou | Tornar laudo legível, corrigir causa, atualizar CI, validar ABI e isolamento antes de qualquer smoke. |
| Waydroid init (Astra 6.2 Ultra) | Investigando init dinâmico Bionic API33 e 22 DT_NEEDED privados | Avaliar interposer restrito aos nós virtuais pré-verificados, preservando init original; se inadequado, recipe Soong exata em runner com espaço; nunca expor kmsg real ou permissões globais. |

Plasma, Omarchy e Sailfish liberaram seus slots após preparar evidências/builds. Os CI acima continuam independentemente da inferência; reativar seus responsáveis quando o artefato estiver aprovado. Não duplicar trabalhos ativos. Se o contexto acabar, primeiro ler este arquivo, os recibos, consultar o SHA/status atual e coordenar a frota antes de prosseguir.

## 4. Ordem sugerida de retomada

1. Verificar CI KWin/Hyprland/PanVK; atualizar nova run se corrigida. Não testar artefato rejeitado.
2. Plasma DSI: kernel/módulos preservados, fallback opt-in e rollback, então prova tátil do dono. Se a sessão abrir, registrar screenshot e conferir retorno.
3. Hyprland nativo com backend software; Omarchy QML parcial já documentado, não repetir 36 imagens.
4. Waydroid Android init → boot_completed → launcher → STK mesmo APK/replay; bloquear benchmarks antes de renderer e telemetria honestos.
5. Emuladores modernos e Wine, mesma bancada/fixos; medir com HUD real e série suficientemente longa depois de validar térmica/renderer.
6. Sailfish: confirmar termos oficiais e rootfs comunitário legítimo; Lipstick aberto já executa/renderiza, não confundir com Home. 
7. Full/Lite: simulação e licenças antes de qualquer flash, dados preservados somente onde demonstrado.
8. Integração de recursos por shell, reteste físico de toque/tile/resizing/OSK/áudio/câmera quando driver estiver pronto. Pressuposto do usuário: não mostrar controles inexistentes e não inventar telemetria.

**Nota:** este é um checkpoint, não release, não ordem para flashear/reparticionar e não promessa de compatibilidade universal. Revalidar estado vivo e novas instruções antes de tocar no aparelho.

## 5. Adendo de fechamento da sessão (atualização após o corte)

- **Full modular:** [builder dry-run e recibo 8edf6af](https://github.com/Deivisan/arch-linux-rodin/blob/8edf6afed6476be3555f1bac6d8660d33e9c740f/lab/rodin-install-plan/README.md#segundo-marco-full-modular-verificável-sem-duplicar-o-staging). 8/8 blobs verificados, 2.386.815.745 B de transporte, 867 pares pacote-versão, 21 divergências. 16 testes (9 + 7), deduplicação content-addressed, EROFS sintético ida/volta byte a byte. Full real BLOCKED por ABI/base/licenças/login; não publicar nem instalar. Worker concluído.
- **Contrato de hardware:** [commit 006b2bd](https://github.com/Deivisan/rodin-mobile-shell/commit/006b2bdbe8250fa5ca7a85bcbb801bf8697b3773): 53 IDs, até quatro leituras, indicador opcional Noctalia, exemplos Plasma/GNOME/Phosh, correção widget Omarchy contra falso USB online/carregando. 23 testes e lint QML PASS offline; NADA aplicado. Próximo: `--cards` no host Rodin supervisionado e prova visual de indicadores reais. Worker concluído.
- **Waydroid:** init OTA é PIE Bionic/API33, bootstrap linker, 22 DT_NEEDED. Em análise interposer apenas para os quatro nós virtuais pré-fornecidos e verificados, preservando original byte a byte, sem passar real kmsg ou privilégios do host. Alternativa é Soong pinado. NÃO considerar boot completo.
- **Emuladores modernos:** RetroArch GLES não aceita diretamente Play! que exige desktop GL 3.2; frontend isolado negociou GL4.6 llvmpipe, mas core não entregou frame. Box64 instalado foi encontrado e Wine 11.23 x86-64 oficial conferido, PEs de teste recompilaram byte a byte. Próximos: loader/execução Windows, Dolphin/Play! sem alegar FPS ou Mali.

As alterações de estado acima prevalecem sobre o quadro de workers do corte inicial.
- **Waydroid novo avanço físico (supera falha de primeiro estágio):** adaptador Bionic ARM64 4 KiB, 20 controles positivos/negativos. Init Android original entrou em SECOND STAGE e iniciou servicemanager e hwservicemanager. Novo bloqueio: Android tenta criar uid_1000 sob uma árvore cgroup montada somente leitura. Próxima prova: delegação estritamente privada, sem afrouxar cgroup do host; boot_completed/launcher ainda não. BMS 35,1 °C e SoC pico 53,2 °C. Teardown limpo. Recibo final ainda em preparação pelo worker.

- **Waydroid novo gate:** delegação cgroup privativa PASS, `uid_*` criado. Boot chega ao selftest BoringSSL; a variante mista da OTA exige AArch32. ELF estático ARM32 de teste recebe ENOEXEC nativo no Rodin. Próxima tentativa: imagem oficial `waydroid_arm64_only`, sem desabilitar checagem criptográfica. Sem launcher.
- **Emulação moderna:** [recibo 31cfbb9](https://github.com/Deivisan/Rodin-Benchmarks/blob/31cfbb97125d427bfbea9f5e6296091423677b06/gaming/evidence/modern/README.md): 22/22 testes, 13 hashes. Box64 executou ELF guest x86-64 com dlopen e checksum 1961128199, RC44; Wine 11.23 `--version` carregou ntdll via Box64 RC0. Dolphin core 2609.0.506 respondeu à API ARM64. Play! não apresentou frame, PE64 console não concluído; não há jogo Windows/GC/PS2 nem FPS aprovado. Recursos privados encerrados.

- **PanVK CI corrigida:** [run 52890959782](https://github.com/Deivisan/rodin-mobile-shell/actions/runs/52890959782) PASS (substitui run falha anterior 52890179532), ELF ARM64 SHA prefixo `75af39f4`. Zero marcadores de controle de energia detectados, 11/11 bibliotecas no cache de linker do Rodin. Manifesto rebuild Vulkan 1.4.363, igual ao atual. Binário preservado no PC; ainda não executado no MC7. Próximo: único ICD/prefixo RO isolado, ABI e smoke leve monitorado somente sem interferência em drivers; não mudar sistema nem alegar ganho.
- **Waydroid recibo atualizado:** [f607940](https://github.com/Deivisan/rodin-mobile-shell/blob/f60794012726964530aa77d3996614885438fb7f/visual-qa/waydroid-native/README.md). Android segunda etapa e serviços Binder/cgroup PASS parcial, ENOEXEC ARM32 provado; variante arm64_only oficial baixando. Não precisa recompilar Soong para essa mudança.
