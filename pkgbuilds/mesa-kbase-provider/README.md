# mesa-kbase-provider + rodin-libglvnd

Estado: projetado e validado sintaticamente no box (2026-12-25, UTC-3).
**Nao foi construido nem instalado** em nenhum sistema ALARM, e nada foi tocado no `rodin-arch`.

## 1. Por que `libglvnd` puxa `mesa` e `llvm-libs`

Fonte: bancos sync do Arch Linux ARM aarch64 (`core.db`/`extra.db` de
`de3.mirror.archlinuxarm.org`, baixados em 2026-12-25) e o `.PKGINFO` dos
pacotes oficiais `libglvnd-1.7.1-1` e `mesa-1:26.3.3-1`.

| Pacote | depends | provides |
|---|---|---|
| `libglvnd 1.7.1-1` | `libxext`, **`mesa`**, **`opengl-driver`** | `libgl`, `libegl`, `libgles`, `libEGL.so=1-64`, `libGL.so=1-64`, `libGLESv2.so=2-64`, `libGLX.so=0-64`, `libGLdispatch.so=0-64`, `libOpenGL.so=0-64` |
| `mesa 1:26.3.3-1` | `libglvnd`, **`llvm-libs`**, `libdrm`, `libelf`, `libxshmfence`, `libxxf86vm`, `spirv-tools`, ... | `opengl-driver`, `libva-driver`, `mesa-libgl=1:26.3.3-1`, `libva-mesa-driver=...` |
| `wlroots0.20 0.20.3-2` | `libglvnd`, **`opengl-driver`**, `libvulkan.so=1-64`, `libseat.so=1-64`, ... | `libwlroots-0.20.so` |
| `umbriel 1.1.0-2` (oficial ALARM) | `libglvnd`, **`mesa`**, `wlroots0.20`, `xorg-xwayland`, `xdg-desktop-portal-umbriel`, ... | — |
| `xdg-desktop-portal-umbriel 1.1.0-1` | `libglvnd`, **`mesa`**, ... | `xdg-desktop-portal-impl` |
| `noctalia 5.8.0-1`, `noctalia-greeter 1.7.3-1`, `luciole 1.3.0-1` | `libglvnd` (sem `mesa` direto) | — |

Conclusoes:

1. A dependencia e **direta e pelo nome**: `libglvnd` declara `depend = mesa`.
   Nao basta fornecer `opengl-driver`; e preciso fornecer o nome `mesa`.
   O comentario do PKGBUILD upstream diz "libglvnd needs mesa for indirect
   rendering" (GLX indireto, `libGLX_indirect.so.0` -> `libGLX_mesa.so`),
   irrelevante para EGL/GLES2 em Wayland.
2. `mesa` e dependencia direta de 68 pacotes do ALARM, inclusive o `umbriel`
   oficial. Por isso os pacotes `rodin-*-bin` **nao** dependem de `mesa` nem
   dos pacotes oficiais `umbriel`/`noctalia`.
3. `opengl-driver` e virtual, exigido por `libglvnd`, `wlroots0.20`,
   `aquamarine` e `hyprland`. Provedores existentes: `mesa`, `mesa-amber`,
   `nvidia-utils`.
4. `libgbm.so.1` **nao** e declarado como `provides` por nenhum pacote
   (o `mesa` stock apenas instala o arquivo). `umbriel` e
   `libwlroots-0.20.so` tem `NEEDED libgbm.so.1`. Os simbolos exportados por
   `libgbm.so.1.0.0` do mesa-kbase e do mesa stock 26.3.3 sao os mesmos
   (38 = 38, diferenca vazia), e todos os `gbm_*` indefinidos de `umbriel`
   (3) e de `libwlroots-0.20.so` (15) existem no mesa-kbase.
5. Os ELF do `libglvnd` nao ligam nada do mesa:
   `libEGL.so.1` -> `libGLdispatch.so.0 libc.so.6`;
   `libGLESv2.so.2` -> `libGLdispatch.so.0 libc.so.6`;
   `libGLX.so.0` -> `libGLdispatch.so.0 libX11.so.6 libc.so.6`.
   O vendor EGL e aberto em runtime a partir de
   `/etc/glvnd/egl_vendor.d:/usr/share/glvnd/egl_vendor.d` (strings de
   `libEGL.so.1.1.0`), ou de `__EGL_VENDOR_LIBRARY_FILENAMES` /
   `__EGL_VENDOR_LIBRARY_DIRS`.

O numero "7 pacotes / 50,5 MiB" medido antes corresponde a transacao de
instalacao do `libglvnd` (download de `mesa` 12,9 MB + `llvm-libs` 37,6 MB
comprimidos somam ~50,5 MB). A lista exata dos 7 nao foi re-medida aqui.

## 2. Estrategia adotada

Dois pacotes, porque `libglvnd` depende diretamente de `mesa`:

- **`rodin-libglvnd 1.7.1-1`**: mesmos arquivos do `libglvnd 1.7.1-1` oficial
  (SHA256 do pacote de origem `15c792ef...`), `depends=('libxext')`,
  `provides` iguais aos oficiais mais `libglvnd=1.7.1`,
  `conflicts=('libglvnd')`, sem `replaces`.
- **`mesa-kbase-provider 26.3.0-1`**:
  - `provides=('mesa=1:26.3.0' 'opengl-driver' 'vulkan-driver' 'libgbm.so=1-64')`
  - `conflicts=('mesa' 'mesa-amber')`
  - `depends=('rodin-libglvnd' ...)` com as libs externas que os ELF do
    mesa-kbase pedem (`libdrm`, `expat`, `libwayland-client.so`, `libxcb`,
    `libx11`, `libxshmfence`, `zlib`, `zstd`, `libdisplay-info`, `libstdc++`,
    `libgcc`, `glibc`), conferidas com `readelf -d` na arvore
    `/opt/mesa-kbase` do build `tt-mesa-kbase-full`.
  - instala `/usr/share/glvnd/egl_vendor.d/50_mesa-kbase.json` com
    `library_path` absoluto `/opt/mesa-kbase/lib/libEGL_mesa.so.0`
    (o JSON original do mesa-kbase usa so o soname, que depende de
    `LD_LIBRARY_PATH` ou ldconfig);
  - instala `/usr/share/vulkan/icd.d/panfrost_kbase_icd.aarch64.json`
    (copia do ICD do mesa-kbase, caminho absoluto);
  - instala `/etc/ld.so.conf.d/rodin-mesa-kbase.conf` -> `/opt/mesa-kbase/lib`
    e roda `ldconfig` no scriptlet, para `libgbm.so.1` resolver sem
    `LD_LIBRARY_PATH`.

O prefixo `/opt/mesa-kbase` **nao** e empacotado nem alterado.

Layout conferido do build `tt-mesa-kbase-full/opt/mesa-kbase` (deivihome,
somente leitura): `lib/libEGL_mesa.so.0`, `lib/libgbm.so.1`,
`lib/libgallium-26.3.0-devel.so`, `lib/libGLX_mesa.so.0`,
`lib/libvulkan_panfrost.so`, `lib/gbm/dri_gbm.so`, `lib/dri/*_dri.so`,
`share/glvnd/egl_vendor.d/50_mesa.json`,
`share/vulkan/icd.d/panfrost_icd.aarch64.json`.
`gbm.pc` registra `gbmbackendspath=/opt/mesa-kbase/lib/gbm`, e as strings de
`libgbm` citam esse caminho, entao `GBM_BACKENDS_PATH` nao e necessario.
Nao foi possivel comparar hashes com `/opt/mesa-kbase` do aparelho (sem acesso).

## 3. Riscos de `provides` / `conflicts`

- `provides=('mesa=...')`: qualquer pacote que dependa de `mesa` passa a ser
  satisfeito por este provedor, mesmo que precise de arquivos que so o mesa
  stock instala (por exemplo `/usr/lib/dri/*_dri.so` para drivers que nao
  existem no mesa-kbase, VA-API `libva-driver`, `libgbm` em `/usr/lib` para
  builds que usam `gbm.pc` com `libdir=/usr/lib`). Aceitavel no rodin, onde
  o unico driver util e o kbase.
- `provides=('mesa=1:26.3.0')`: satisfaz dependencias versionadas ate
  `mesa<=1:26.3.0`. Se algum pacote pedir `mesa>=` versao maior, falha.
- `conflicts=('mesa' 'mesa-amber')`: impede instalar o stock depois por
  acidente. Um `pacman -Syu` que tente instalar `mesa` vai propor remover
  `mesa-kbase-provider`. **Nao aceitar** essa remocao sem revisar.
- `conflicts=('libglvnd')` no `rodin-libglvnd`: se o `libglvnd` oficial
  estiver instalado, `pacman -U` pergunta se deve substitui-lo. Os dois tem
  os mesmos arquivos, entao a substituicao e segura, mas deve ser conferida.
- Ordem importa em sistema limpo: se `wlroots0.20` for instalado **antes**
  de `rodin-libglvnd` e `mesa-kbase-provider`, o pacman escolhe o
  `libglvnd` oficial (nome exato) e o provedor `mesa` do repositorio,
  puxando `mesa` + `llvm-libs`. Instalar os provedores primeiro, ou instalar
  tudo numa unica transacao com os pacotes locais.
- `ld.so.conf.d`: `/opt/mesa-kbase/lib` entra no cache global. Como o
  conflito impede o mesa stock, nao ha dois `libgbm.so.1`. Sem
  `LD_LIBRARY_PATH`, processos fora da sessao tambem passam a usar o
  mesa-kbase. Isso e desejado no rodin, mas muda o comportamento global.
- `libGLX_mesa.so` do mesa-kbase depende de `libXext`/`libXxf86vm`; so
  importa para GLX/Xwayland, desligado na config mobile.

## 4. Validacao antes de qualquer instalacao no aparelho

Somente em container `menci/archlinuxarm:base-devel` (aarch64), no CI.
Checklist completo em `../VERIFY.md`.

Resumo:
1. Construir os pacotes com `makepkg` como usuario sem privilegio.
2. Container limpo: instalar `rodin-libglvnd`, `mesa-kbase-provider`,
   depois `wlroots0.20`, `rodin-umbriel-bin`, `rodin-noctalia-bin`,
   `rodin-mobile-session`.
3. `pacman -Q mesa llvm-libs` deve responder "nao encontrado" para ambos.
4. `pacman -Qi libglvnd` deve mostrar `rodin-libglvnd`.
5. Com um `/opt/mesa-kbase` de teste (ou o real, fora do aparelho),
   `ldconfig -p | grep -E 'libgbm|libEGL_mesa'` e `ldd` dos binarios sem
   "not found".

## 5. Rollback

No container, ou futuramente no aparelho somente com OK explicito:

```sh
pacman -Rns rodin-mobile-session rodin-noctalia-bin rodin-umbriel-bin
pacman -Rns mesa-kbase-provider rodin-libglvnd
ldconfig
pacman -Q mesa llvm-libs libglvnd   # deve continuar ausente, como antes
```

Se o `libglvnd` oficial estava instalado antes e foi substituido:

```sh
pacman -S libglvnd    # reinstala o oficial (puxa mesa + llvm-libs)
```

`/opt/mesa-kbase` nao e removido por nenhum desses pacotes.
Antes de qualquer mudanca no aparelho, salvar a lista de pacotes:
`pacman -Qqen > /root/pkg-explicit-antes.txt` e `pacman -Qqn > /root/pkg-native-antes.txt`.
