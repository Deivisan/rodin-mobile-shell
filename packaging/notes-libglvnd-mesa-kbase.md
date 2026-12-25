# Armadilha `libglvnd` → `mesa` stock e envs do mesa-kbase

## O problema
No Arch Linux ARM `aarch64`, `libglvnd 1.7.1-1` depende de `mesa`, que puxa `llvm-libs`: **7 pacotes / 50,5 MiB** (medido em 2026-12-25).
Umbriel, Noctalia, greeter, luciole e phoc dependem de `libglvnd`. Instalar esses pacotes direto no aparelho traz o Mesa stock por cima do mesa-kbase.

## Como o CI trata
O container de build usa o Mesa stock (só para headers e link). O artefato é um `tar.zst` com a árvore instalada, **sem** resolver dependências no aparelho.
`dist/NEEDED.txt` lista as bibliotecas exigidas e `dist/PACKAGES.txt` as versões do ambiente de build.

Pendente: empacotar (PKGBUILD) com um provider de `libglvnd/egl/gbm` apontando para o mesa-kbase.

## Variáveis de ambiente
Mínimo para EGL/GLES2 + GBM (medido: PASS offscreen em surfaceless e `/dev/dri/card0`):

```sh
export LD_LIBRARY_PATH=/opt/mesa-kbase/lib
export PAN_KMOD_RESTRICT_TO_BACKENDS=kbase
export PANFROST_KBASE_DEVICE=/dev/mali0
export PANFROST_KBASE_GL_DEFAULT=panfrost   # sem ela: EGL_NOT_INITIALIZED / gbm_create_device NULL
```

Só para clientes Vulkan (PanVK): `PANVK_KBASE_DEVICE=/dev/mali0`.

## Pegadinhas
- `libEGL_mesa.so.0` é vendor GLVND (só exporta `__egl_Main`): precisa do dispatcher do libglvnd.
- Em `card0` o primeiro config EGL é `AR30`; pedir `XR24`/`AR24` sem casar o visual dá `EGL_BAD_MATCH`.
- Se o wlroots falhar em `eglQueryDevicesEXT` (`EGL_BAD_PARAMETER`), será preciso um shim que oculte as extensões `EGL_EXT_device_*`.
