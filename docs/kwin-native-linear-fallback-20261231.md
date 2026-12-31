# KWin 6.8.4 nested Wayland — candidato experimental udmabuf LINEAR

**Estado:** primeiro gate de protocolo corrigido no Rodin; segundo gate de render device confirmado; patch opt-in + testes de contrato de bancada PASS; build ARM64 CI pendente. Nenhuma alteração de driver, DRM master, pacote do dispositivo ou versão estável do Umbriel/KWin.

## Receibo pós-correção do Umbriel

Consulta somente registry, conexão direta e no mesmo sandbox absoluto do parent: rc0 em ambos. A nova build Umbriel anuncia `wp_single_pixel_buffer_manager_v1` v1 em ambos; demais requisitos de WaylandDisplay v6.8.4 presentes. O parent anuncia linux-dmabuf v4 e main device 0xe200 (card0). No sandbox, lookup de 0xe200 falha por node ausente. Inventário de dev_t via stat/sysfs, sem abrir nós DRM/Mali:

| dispositivo | dev_t | uso |
|---|---|---|
| card0 | 226:0 | primary KMS physical, não exposto |
| card1 | 226:1 | primary VKMS, não exposto |
| renderD* | ausente | sem render node dedicado |
| udmabuf | 10:258 (0xA102) | já permitido no laboratório |
| mali0 | 10:282 | kbase char node, não exposto |

Parent feedback: tranche **target 0xe200 / flags:none**, AR24 e XR24 ambos com modifier LINEAR 0 explícito. Isso permite considerar um software allocator, mas não comprova import EGL do buffer real.

Fonte exata KWin v6.8.4 tag commit [0fc378024a1bc85c6105a347cba626e2e9051bb6](https://invent.kde.org/plasma/kwin/-/tree/0fc378024a1bc85c6105a347cba626e2e9051bb6). GpuManager cria software RenderDevice via UDMABUF e EGL_MESA_device_software; registra dev_t de udmabuf na compatibility map. A função compatibleRenderDevice consulta **dev_t exato**. Quando não há DRM nodes no sandbox, não há entrada para mainDevice 0xe200; o backend Wayland só oferta OpenGL se o device compatível existe. Portanto apenas corrigir single-pixel não permite repetir a mesma tentativa. No dispositivo não existe renderD separado; não é seguro conceder card0/KMS ou mali0 para contornar o problema.

## Candidato

[Patch](../patches/kwin/0001-explicit-nested-linear-udmabuf.patch), software-only, explicitamente ativado por `KWIN_WAYLAND_UDMABUF_LINEAR_FALLBACK=1`, exclusivamente quando:
- a rota exata de renderDevice não existe,
- o único RenderDevice disponível é o software udmabuf real do GpuManager,
- feedback parent main-device / non-scanout tem ambos os formatos AR24/XR24 com LINEAR explícito.

Em qualquer outra situação, a rota upstream não muda. O filtro usa as tranches exatas (não o agregado formats(), que pode misturar tranches quando os dois lookups retornam null). Restringe as swapchains principal/cursor e formatos expostos; desabilita direct scanout/importScanoutBuffer na rota software. Feedback que perca o contrato deixa de autorizar frames. Não abre novos devices nem amplia permissões; não modifica compositor pai ou driver. É patch para KWin **isolado**, não mudança no KWin global.

## Testes e build

- [Contrato C++](../tests/kwin-linear-fallback-contract.cpp): 16 asserts PASS no PC, compilação leve do mesmo header com Qt6Core/libdrm, sem iniciar GUI, hardware ou inferência. Positivos/negativos de device exato, scanout-only, modifier inválido, formato incompleto, main zero, opt-in desativado, presença de rota exata/hardware e duas tranches válidas. Não é build integral do compositor.
- Patch foi criado contra subset upstream v6.8.4 cujos arquivos foram lidos de fonte oficial; dry-run será executado no tar upstream completo no CI.
- Build pesado apenas CI ARM64, seguindo AGENTS: fonte oficial KDE SHA f5aab060c861f0961b747585da631d7bd781052d5096335af2afbec535daad2b, patch oficial Arch kwin 6.8.4-3 SHA 82e522e47e8eb316a6a4c75c602c32226687678d21267889bf6066900022c8f2, receita [build-kwin-linear-fallback.sh](../packaging/ci/build-kwin-linear-fallback.sh). O job manual separado da variante Plasma usa um único runner.
- Nenhum build verde prova import pelo compositor pai. Antes do próximo trial DSI: comparar PACKAGES/NEEDED/ABI/build IDs com stage atual, verificar somente software udmabuf e mínimo canário de import AR/XR LINEAR com `created/failed` em superfície dedicada (não assumir sucesso pelo anúncio), depois lease/watchdog/rollback. Não fazer stress ou acessar card0. A galeria de 35 fotos native virtual permanece comprovada, sem promover este candidato a release.
