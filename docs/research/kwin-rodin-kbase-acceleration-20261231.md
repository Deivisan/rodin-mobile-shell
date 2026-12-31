# Plasma Mobile / KWin: rota de aceleração nativa no Rodin .166

**Estado: análise de fonte + recibos existentes. Nenhum novo teste no telefone, nenhum driver/kernel/Mesa global alterado.** Esta frente não disputa a validação do worker Plasma. O objetivo é acelerar o KWin aninhado no Umbriel, não assumir DRM master do painel.

## O que está comprovado

| Peça | Evidência | Limite |
|---|---|---|
| Hardware .166 | [Inventário físico pós single-pixel-buffer](https://github.com/Deivisan/rodin-mobile-shell/blob/fbaaac3fec5a3bd1acc2b59f230bfdf415db971d/visual-qa/plasma-native-20261231/post-umbriel-protocol-receipt.json): card0 = 226:0, card1 = 226:1, **sem renderD***; mali0 char 10:282; udmabuf 10:258. | O card0 é DRM de display, não GPU render node. |
| Mesa ativo | [Recibo do boot .166 em 29/12](https://github.com/Deivisan/arch-linux-rodin/blob/1b8477516866d3da8dda2d055036c37d8eaa57f7/docs/swarm/arch-fisico-boot-20261229.md): Mesa 26.3-devel git-2f7cea2a59, Mali-G720 MC7, EGL 1.5, GL 3.1/GLES 3.1. [Notas de empacotamento](../../packaging/notes-libglvnd-mesa-kbase.md): EGL/GLES2+GBM em surfaceless e card0. | O pbuffer separado não demonstra o compositor KWin. |
| Umbriel como pai | [Canário real](https://github.com/Deivisan/rodin-mobile-shell/blob/266c0f7/visual-qa/plasma-native-20261231/parent-udmabuf-import-canary.json): 64² udmabuf, AR24 e XR24 LINEAR ambos async CREATED, main dev_t 0xe200, sem superfície/attach. | Isso prova aceitação do buffer de software, não exportador GBM Mali, frames vivos ou sincronização. |
| Plasma .166 | A sessão virtual e a apresentação DSI aninhada do worker continuam sendo o baseline de software. O launcher de diagnóstico usa somente udmabuf, esconde card0/mali0 e exporta `LIBGL_ALWAYS_SOFTWARE=1` e `QT_QUICK_BACKEND=software`. | DSI fullscreen abaixo do Umbriel não é KWin direto no DRM nem evidência de aceleração. |
| Vulkan baseline | [Benchmark curto físico](https://github.com/Deivisan/Rodin-Benchmarks/blob/2ab51107a62d7f6003bc9e36843645bfc9df674a/gaming/evidence/modern/README.md#fps-sem-o-limitador-do-jogo-medido-no-rodin): 128² offscreen, pixels válidos, fences concluídas durante 3s. | Não demonstra Vulkan como backend do KWin ou FPS de jogo. |

## Causa concreta da escolha de software

Fonte KWin 6.8.4, tag resolvida para **0fc378024a1bc85c6105a347cba626e2e9051bb6**:

- [GpuManager](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/core/gpumanager.cpp): no construtor abre udmabuf e cria o RenderDevice software. Por padrão `scanForRenderDevices()` lista somente render nodes. Mas **KWIN_RENDER_NODES** substitui essa enumeração por caminhos explícitos, sem exigir nome renderD128. `addDevice()` recalcula o mapa de compatibilidade. Com DRM_BUS_PLATFORM, `findCompatibleRenderDevice()` prefere EGL hardware; um card0 explicitamente aberto pode ser candidato. Não precisa apresentar mali0 como DRM falso.
- [RenderDevice::open](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/core/renderdevice.cpp) chama [DrmDevice::openWithAuthentication](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/core/drmdevice.cpp) → `gbm_create_device(fd)` → `eglGetPlatformDisplayEXT(EGL_PLATFORM_GBM_KHR,...)`. Sem authenticatedFd, esse caminho não executa drmAuthMagic. Não usar o backend DRM: mantenha backend Wayland nested e Umbriel proprietário do painel.
- [EglDisplay](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/opengl/egldisplay.cpp) exige `EGL_KHR_no_config_context`, `EGL_KHR_surfaceless_context`; `determineRenderNode` tenta render node e cai no display node. [EglContext](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/opengl/eglcontext.cpp) realmente usa GLES (pede versão ≥2), não exige GL 4.6. O subconjunto GL 3.1/GLES3.1 já medido no Rodin é a primeira rota a tentar.
- A [adaptação anterior udmabuf](https://github.com/Deivisan/rodin-mobile-shell/blob/fbaaac3fec5a3bd1acc2b59f230bfdf415db971d/patches/kwin/0001-explicit-nested-linear-udmabuf.patch) é intencionalmente software-only. Não remover esse guard e não etiquetar fake device como GPU. O caminho normal deve ganhar o mapa por device real.

A raiz é uma separação de identidades de alocação/render: Umbriel publica main dev_t de card0; KWin restrito ao sandbox software só tem udmabuf. A ausência de render node não significa necessariamente falta de EGL/GBM hardware, pois o fork Mesa suporta display DRM + render kbase.

## Configuração candidata mínima (validar antes de iniciar sessão)

Mesma versão KWin/Qt, raiz isolada e sessão Wayland nested já comprovadas, sem instalar pacote Mesa. Primeiro apenas KWin GLES; em teste separado, habilitar aceleração do plasmashell/Qt Quick.

```sh
# Dentro do namespace de candidato, NÃO exportar globalmente na sessão ativa.
# Reusar exatamente a biblioteca de Mesa-kbase da sessão validada.
unset LIBGL_ALWAYS_SOFTWARE VK_ADD_DRIVER_FILES VK_LOADER_DRIVERS_SELECT
export LD_LIBRARY_PATH=/opt/mesa-kbase/lib
export LIBGL_DRIVERS_PATH=/opt/mesa-kbase/lib/dri
export GBM_BACKENDS_PATH=/opt/mesa-kbase/lib/gbm
export __EGL_VENDOR_LIBRARY_FILENAMES=/etc/rodin-mobile/50_mesa-kbase.json
export PAN_KMOD_RESTRICT_TO_BACKENDS=kbase
export PANFROST_KBASE_DEVICE=/dev/mali0
export PANFROST_KBASE_GL_DEFAULT=panfrost
export MESA_LOADER_DRIVER_OVERRIDE=panfrost
export PAN_USE_KRAID=0
export KWIN_RENDER_NODES=/dev/dri/card0
export KWIN_DISABLE_VULKAN=1
# No primeiro A/B, manter QtQuick como no baseline. Na segunda fase:
# unset QT_QUICK_BACKEND
# export QSG_RHI_BACKEND=opengl
```

A variável GLVND acima é o caminho usado no recibo do boot; se a instalação atual usa o manifesto no prefixo, fixar o **manifesto real** e verificar SHA/ELF, não trocar simultaneamente dispatcher/vendor. O launcher deve montar prefixo, manifesto e metadados de sysfs estritamente necessários como RO. Adicionar **só** card0/mali0 com permissões existentes, usuário não-root, sem input, sem card1, sem bus do host, sem DRM master/libseat da tela, sem KMS. libdrm pode exigir leitura de sysfs dos nós; se faltar, resolver metadado nessa sandbox, não criar render node fictício. Não carregar o shim EGL do Umbriel automaticamente: ocultar EGL_EXT_device_* pode mascarar identificação requerida pelo KWin.

Fonte Mesa instalada `2f7cea2a59289c95cf52a50f6b6495ee5ab23308`:

- [loader.c](https://github.com/Alhkxsj/mesa/blob/2f7cea2a59289c95cf52a50f6b6495ee5ab23308/src/loader/loader.c#L429-L460) reconhece PANFROST_KBASE_DEVICE, dá prioridade à variável explícita de driver, e diferencia Panfrost nativo de Zink.
- [pan_screen.c](https://github.com/Alhkxsj/mesa/blob/2f7cea2a59289c95cf52a50f6b6495ee5ab23308/src/gallium/drivers/panfrost/pan_screen.c#L688-L696) anuncia import/export DMA-BUF; [kbase_kmod.c](https://github.com/Alhkxsj/mesa/blob/2f7cea2a59289c95cf52a50f6b6495ee5ab23308/src/panfrost/lib/kmod/kbase_kmod.c#L470-L532) abre heap lazy quando BO precisa exportar. O primeiro gate deve detectar se necessita `/dev/dma_heap/system` (ou outro heap existente explicitamente confirmado pelo mantenedor); exportar só esse device, não toda a árvore. A variável `PANVK_KBASE_DMA_HEAP` aceita caminho, mesmo com Gallium; jamais criar ou mudar permissões do nó para contornar falha.
- Não usar Zink como primeiro teste. É tradução GL→Vulkan, e [fallback EGL DRM-less](https://github.com/Alhkxsj/mesa/blob/2f7cea2a59289c95cf52a50f6b6495ee5ab23308/src/egl/drivers/dri2/egl_dri2.c#L933-L947) usa Vulkan WSI para apresentação Wayland. KWin nested não usa vkQueuePresentKHR nem wl_egl_window nesses layers: usa GBM BO, importa o BO como textura/FBO e submete wl_buffer. O [openVulkanDevice](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/core/renderdevice.cpp) exige VK_EXT_physical_device_drm, render dev_t correspondente, capacidade exportar sync fd, external memory/dma-buf/modifiers. Mali kbase não tem aquele render node; selecionar PanVK por ICD sozinho não basta. Mantê-lo desativado nesta prova evita criar dispositivo adicional ou ativar o caminho de energia do ICD ativo.

## Gates curtos e discriminantes (somente o dono do lease executa)

1. **Namespace e ELF:** confirmar hashes e closure do Mesa atual, dispatcher GLVND, vendor DSO, DRI panfrost e GBM. Nada de trocar libEGL/libgbm global. Ausência de renderer ou device requerido é bloqueio, não motivo para alargar todo /dev.
2. **EGL/GBM real, sem janela:** prova pequena com card0 e Mali0: `gbm_create_device` + `EGL_PLATFORM_GBM_KHR` + contexto GLES e FBO, GL_RENDERER explicitamente Mali-G720 MC7 (Panfrost), versão, extensões import/modifiers, native-fence; readback determinístico simples e erro EGL/GL zero. Rejeitar llvmpipe, softpipe, swrast. Um eglinfo surfaceless externo sozinho não é prova do KWin.
3. **Exportação verdadeira:** usar BO de GBM criado no mesmo renderer, 64×64 AR24/XR24 LINEAR, validar formato/stride/offset/planes/modifier e fd, desenhar padrões distintos, terminar render (glFinish nesta canária), readback. Enviar com linux-dmabuf `create` assíncrono do [canário já existente](https://github.com/Deivisan/rodin-mobile-shell/blob/266c0f7/tests/kwin-parent-dmabuf-canary.c), mas **substituir memfd por GBM real**; confirmar CREATED, sem superfície no primeiro ensaio, destruir. CREATED ainda não comprova pixels apresentados.
4. **Sincronização:** fonte [pan_screen.c](https://github.com/Alhkxsj/mesa/blob/2f7cea2a59289c95cf52a50f6b6495ee5ab23308/src/gallium/drivers/panfrost/pan_screen.c#L929-L935) informa `native_fence_fd = !panfrost_is_kbase(dev)`. [KWin EGLNativeFence](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/opengl/eglnativefence.cpp) sem native fence faz só glFlush, não glFinish; [endFrame primário e cursor](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/backends/wayland/wayland_egl_backend.cpp) entregam buffer nesse caminho. Não supor sincronização implícita de BO DMA-BUF externo ao kbase. Se não validada, um fallback opt-in restrito ao nested kbase deve terminar render antes de entregar ambos os layers (glFinish como diagnóstico/primeiro fallback, não política de performance final), desabilitar direct-scanout nesses layers até provas de fence/release, limitar formatos AR24/XR24 LINEAR da tranche real. Não fingir explicit sync, não usar sleep fixo. Teste com dois padrões e release do pai; só depois buscar alternativa assíncrona.
5. **KWin próprio:** log `Added render device /dev/dri/card0: Mali-G720...` mais `org.kde.KWin /KWin supportInformation` no D-Bus **privado do candidato**, extrair somente linhas `OpenGL renderer string`, versão/compositing e driver. O [código Workspace::supportInformation](https://github.com/KDE/kwin/blob/0fc378024a1bc85c6105a347cba626e2e9051bb6/src/workspace.cpp#L2023-L2024) usa GLPlatform do compositor; eglinfo do processo externo ou QtQuick GPU não basta. Conferir mapeamento do prefixo e fd /dev/mali0 no PID KWin conhecido, verificar janela fullscreen do pai, frame efetivamente recebido/captura diferente após interação e ausência de falhas. Uma captura estática ou log `eglInitialize succeeded` não basta. Relatar **PASS KWin GLES aninhado** só com renderer do compositor + frame importado, não PASS DRM físico direto. Confirmar rollback.
6. **Plasmashell:** só após compositor aprovado, manter mesmo tema/efeitos e comparar `QSG_RHI_BACKEND=opengl`, retirar QT_QUICK_BACKEND software apenas da raiz privada. Medir CPU/RAM/frame time e responsividade em curta janela, cache e resolução fixos. 60 Hz de apresentação não mede FPS sem limitador. Não executar carga prolongada enquanto gate térmico/DVFS seguir pendente.

### Se falhar, não recomeçar do zero

| Sinal | Próximo discriminante |
|---|---|
| card0 não entra no mapa | Conferir `drmGetDevices2` e dev_t do pai; `KWIN_RENDER_NODES` já abre `card0`. Só se faltar compatibilidade, alterar WaylandBackend::initialize a procurar `GpuManager::findDevice(mainDevice)` **quando explicitamente permitido, mesmo dev_t e EGL hardware comprovado**; não apontar para um GPU qualquer nem alterar o fallback software existente. |
| eglInitialize falha / llvmpipe | Fixar GLVND, GBM loader e DRI path; confirmar env PANFROST. Testar contexto no mesmo namespace; não usar shim cego nem mudar Mesa do aparelho. |
| FBO renderiza, BO export falha | Gate do heap/export e formato. Corrigir alocador/integração userspace, não tentar zink indiscriminadamente nem inventar importação. |
| BO async CREATED, mas tela preta/rasgos | Verificar sincronização, pixels e `wl_buffer.release`, desativar direct-scanout no caminho isolado, glFinish como hipótese delimitada. |
| Renderer Mali e quadro vivo, mas segue lento | Distinguir KWin acelerado de QtQuick software; testar Qt Quick OpenGL separado. Comparar CPU, frame times e efeitos antes de mexer no kernel. |

Os gates P0–P6 são novos testes propostos, não resultados executados nesta auditoria. O worker Plasma decide a execução sob autorização/lease, limite térmico conhecido e rollback.

## Identidade das fontes verificadas

```text
KWin gpumanager.cpp           495a8f5f0d2492c0c6391c5a0c7ca1db03d06b1263dafcc861895466a37279ee
KWin renderdevice.cpp         335ab1b24ec9a3142b4225e069016417aaa0c894958a2c5e0e6bf41aad9c2d20
KWin egldisplay.cpp            13a75470bd2600a3b68f21564a8aa17824bb1b0e16d5ba91b5b628c8f810359a
KWin eglnativefence.cpp        cc4c88ef3b34dd15ed3f677cac6a7059ad2f37baead05893fed86f4730219f32
KWin wayland_egl_backend.cpp  105df2d540bff9c2a89e1ec3b1959f918002df176ab31501b1da2bc74fb6ae17
Mesa loader.c                 9d463aaa476050556947d12894bde3a2b118800eaa5e1bf2d81112a2eaec7220
Mesa pan_screen.c             d41fe3be36bc8961d9b64a24e74b6b72e04acb49ab0622c63d9207b979bd443f
Mesa kbase_kmod.c             2499a9604085b1b7df65a57192a92eb0c50aeffdbe55aac572fa97f41cd942f9
```
