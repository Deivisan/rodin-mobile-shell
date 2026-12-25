# RODIN-HARDWARE-PUZZLE — como cada peça se encaixa no POCO X7 Pro (rodin)

Data: 2026-12-25 (UTC-3). Modelo interno de trabalho; não é material de apresentação.
Fontes: `../levantamento-inicial-2026-12-25.md`, `../medicoes-gbed4-2026-12-25.md`,
`../research-android-parity-2026-12-25.md`, `../drafts/`, fontes fixadas `../tagsrc/{umbriel-v1.1.0,noctalia-v5.8.0}`,
`../refs/stevia`. **Sem acesso ao `rodin-arch`** nesta rodada; nada foi escrito nos repositórios locais do usuário
.

Legenda: **[medido]** código/medição registrada; **[doc]** doc local anterior; **[estimativa]** parâmetro de projeto ou dado não medido no DT; **[derivado]** calculado aqui por `check_layout_1220x2712.py`.

---

## 1. Pilha ponta a ponta

```
HW  MT6899 · Mali-G720 MC7 · DSI-1 AMOLED 1220x2712 (~446 ppi, 6.67", 20:9)
    Goodix GT9916 SPI touch 10 slots (/dev/input/event0) + FOD · LED lcd-backlight (max 16383)
    sem rtc0 · sem /dev/fb* · sem CONFIG_VT · sem CONFIG_FB
 │
kernel 6.6.166-android15
    mali_kbase (/dev/mali0) · mediatek-drm + kmsro (/dev/dri/card0, sem renderD*)
    Goodix IRQ storm ~135 IRQ/s parado, 0 eventos evdev [medido 11:41]
    /dev/xiaomi-fp (xiaomi_spi_tee, não carregado) + TEE MITEE · MI_DISP_IOCTL_SET_LOCAL_HBM
    doze_brightness 1 (HBM) / 2 (LBM) · painel 30/60/90/120 Hz (video mode, DSC)
 │
graphics  mesa-kbase (GLVND vendor, só __egl_Main)
    env: LD_LIBRARY_PATH=/opt/mesa-kbase/lib, PAN_KMOD_RESTRICT_TO_BACKENDS=kbase,
         PANFROST_KBASE_DEVICE=/dev/mali0, PANFROST_KBASE_GL_DEFAULT=panfrost
    gotcha: 1º config EGL em card0 é AR30 → EGL_BAD_MATCH se o visual não casar
    gbm_surface 64x64 OK nos 8 formatos, modifier 0x0 (linear) [medido]
    armadilha de pacote: libglvnd → mesa stock + llvm-libs (evitar)
 │
session  rodin-archcon.service segura o master (troca exige OK explícito)
    seatd vs logind (aberto) · autologin systemd (decidido) vs greetd vt="none" (pronto em paralelo)
 │
compositor  umbriel v1.1.0 (wlroots 0.20, umbrielfx GLES2-only)
    zwlr_layer_shell_v1 · zwp_input_method_v2 · zwp_text_input_v3 · zwp_virtual_keyboard_v1
    ext_session_lock_v1 · wp_fractional_scale_v1 + wp_viewporter · sem zwlr_output_power_management
    wl_touch entregue, mapeado para DSI- · SEM gestos de touchscreen nativos
    tamanho lógico = ceil(físico / escala) [src/output/output.cpp:1876-1877]
 │
shell  noctalia v5.8.0 (nativo, GLES)
    barra/lock/notificações/MPRIS/OSD/idle · [[layer]] de plugin (overlay, click_through)
    gaps: brilho só procura /sys/class/backlight (rodin = LED lcd-backlight);
          API de plugin sem lista de notificações nem bateria;
          lockscreen fica fora do text-input-v3 de propósito [lock_surface.cpp:727]
 │
apps / OSK / gestos
    stevia 0.59.0 (input-method v2 + virtual-keyboard) · lisgd 0.4.0 (evdev, bordas) · foot
```

### Onde cada peça "quebra" hoje (encaixe)
| Junção | Estado | Consequência visual/arquitetural |
|---|---|---|
| kernel → graphics | EGL/GBM offscreen PASS; scanout real de buffer linear no mediatek-drm não testado | QA headless não prova scanout |
| graphics → pacote | libglvnd puxa mesa/llvm-libs | PKGBUILD precisa `provides` do mesa-kbase |
| session → compositor | archcon é master; sem VT | greetd só com `vt="none"`; autologin decidido |
| compositor → shell | protocolos ok; sem gestos touch | lisgd por fora (evdev), eventos chegam também ao app |
| shell → brilho | `/sys/class/backlight` vs LED | slider nativo tende a não achar o painel |
| shell → lock | lock fora de text-input-v3 | Stevia provavelmente não abre no lock → PIN por teclado físico ou keypad próprio (confirmar em sessão) |
| shell → digital | só fprintd | ícone FOD apenas visual |

---

## 2. Geometria do painel

Constantes físicas: 1220x2712 px; diagonal 6.67" → **445,84 ppi**, **17,553 px/mm**, área ativa ≈ **69,5 x 154,5 mm** [derivado].

### 2.1 Escalas e arredondamento
| escala | lógico exato | lógico Umbriel (ceil) | sobra lógico×escala | 48 dp Android em px lógicos | px lógico em mm |
|---|---|---|---|---|---|
| 2.0 | 610 x 1356 | **610 x 1356** | 0 x 0 | 66,9 | 0,114 |
| 2.5 | 488 x 1084,8 | **488 x 1085** | 0 x **0,5 px** | 53,5 | 0,142 |
| 3.0 | 406,67 x 904 | **407 x 904** | **1,0 px** x 0 | 44,6 | 0,171 |

- 2.5 e 3.0 são representáveis no `wp_fractional_scale_v1` (múltiplos de 1/120: 300 e 360).
- Em 2.5 a área lógica é 0,5 px físico mais alta que o painel; o Umbriel clipa layers na `layerArea` arredondada para cima "so at fractional scales a full-output layer still covers the last physical row" [output.cpp:1899]. Não quebra, mas qualquer conta `físico = lógico × 2.5` na última linha cai fora do painel por 0,5 px; bordas de 1 px podem ficar meio pixel.
- Escala 3 (usada no `monitors.xml` do GNOME Mobile) deixa a largura lógica em 407 e foi recusada pelo mutter 51 em registro anterior.

### 2.2 Features físicas → lógicas [derivado]
| feature | físico | lógico @2.0 | lógico @2.5 |
|---|---|---|---|
| cutout câmera (78x102) | x 571..649, y 0..102 | x 285,5..324,5, y 0..51 | x 228,4..259,6, y 0..40,8 |
| FOD Goodix (210x210) | x 505..715, y 2339..2549 | x 252,5..357,5, y 1169,5..1274,5 | x 202..286, y 935,6..1019,6 |
| centro FOD | (610, 2444) | (305, 1222) | (244, 977,6) |
| raio de canto | 106 px **[doc: overlay Android `FrameworksResOverlayRodin.apk`; não é DT → tratar como estimativa conservadora]** | 53 | 42,4 |
| fim do FOD até a base | 163 px (9,3 mm) | 81,5 | 65,2 |

Retângulos tratados como semiabertos: `x 571..649` = 78 px de largura.

---

## 3. Encaixes verificados (resultado do script)

Saída completa: `report.txt` / `report.json`. Resumo: **FAIL=16, WARN=18**.

### 3.1 Barra superior × cutout
- Draft: `thickness = 32` lógico. @2.0 = **64 px físicos**; @2.5 = **80 px físicos**. O cutout vai até **y=102** → o furo invade **38 px** (@2.0) ou **22 px** (@2.5) da área de apps abaixo da barra. Default do Noctalia (34) também falha (68 / 85 px).
- Mínimo para a barra cobrir o cutout: **thickness 51 @2.0** (102 px fís) ou **41 @2.5** (102,5 px fís). Reserva 3,8% da altura nos dois casos.
- `media_island` (notoxus) está em `center` → centrado em x=610, **sempre sobre o furo** nas duas escalas e nas duas alturas de barra. Tirar do centro.
- Folga lateral clock→cutout / cutout→battery é confortável (≥ 86 px físicos em todos os casos estimados), então start/end cabem ao lado do furo.

### 3.2 Cantos arredondados × widgets das pontas
- Com `padding = 8` lógico e `margin_ends = 0`, `launcher` (esquerda) e `session` (direita) ficam parcialmente fora do vidro nos cantos (r=106) em todas as combinações.
- No topo dos widgets (y≈8 físico @2.0, y≈10 @2.5) o canto corta até x≈65,6 / 61,1 px físicos → **padding + margin_ends ≥ 33 lógico @2.0** ou **≥ 25 lógico @2.5** para o ícone inteiro ficar visível. [r=106 é do overlay Android; confirmar visualmente.]

### 3.3 Dynamic Island
- Pill recolhida proposta **340x112 px físicos**, centrada, top 0: contém o cutout. @2.0 lógico x 220..390, y 0..56; @2.5 x 176..312, y 0..44,8.
- Pill expandida proposta **900x320 px físicos**: contém o cutout; @2.0 x 80..530, y 0..160; @2.5 x 64..424, y 0..128. Expandida cobre widgets laterais da barra (esperado; overlay acima da barra, então a barra deve ocultar/escurecer ou aceitar cobertura).
- Recolhida de 340 px **colide com clock/battery** quando a barra é alta (t51/t41), porque ícones e textos crescem com a espessura. Largura máxima da recolhida sem tocar clock/battery (estimados): **≈284 px físicos @2.0**, **≈234 px @2.5**; mínimo para conter o cutout: 94 px.
- Pill abaixo do cutout (alternativa): y 114..186 físico.
- Gesto de puxar do topo (faixa 80 px) coincide com a pill no centro → lisgd precisa ignorar início dentro da pill, ou pill `click_through` quando ociosa.

### 3.4 FOD × OSK × lockscreen × gesto inferior
- FOD termina 163 px acima da base; zona de gesto inferior de 80 px **não** alcança o FOD (folga 83 px).
- Stevia (`refs/stevia/src/pos-size-manager.c`): default **200 lógico**; `auto-portrait` (default ligado) mira **40 mm físicos** se o output informar tamanho em mm.
  - default 200: 400 px fís @2.0 (14,7%), 500 px fís @2.5 (18,4%) → topo y=2312 / 2212 → **cobre o FOD inteiro**.
  - auto 40 mm: **≈702 px fís (25,9%)**, topo y≈2010 → cobre o FOD inteiro, independe da escala.
  - 35% (conservador): 949 px fís.
  - Se o DSI informar 0 mm, cai no default 200 lógico (depende da escala). Qual tamanho em mm o `card0-DSI-1` informa **não foi verificado**.
- Área útil acima do OSK e abaixo da barra que cobre o cutout: auto 40 mm → 1908 px fís (954 lógico @2.0, 763 @2.5); default → 2210 / 2110 px fís.
- **Lockscreen Noctalia**: login box padrão fica em `panelY = sh - panelHeight - 84` lógico [lock_surface.cpp:1381].
  - @2.0 regular: y 2380..2544 físico; compact: 2404..2544 → **sobrepõe 78% / 67% do FOD**.
  - @2.5 regular: y 2297,5..2502,5; compact: 2327,5..2502,5 → **sobrepõe 78%**.
  - Layout regular tem largura mínima nominal 720 lógico, maior que a tela (610/488) → largura efetiva 578 / 456.
  - Proposta: mover o widget `login_box` (cx/cy) para cima do FOD, base a 40 px do topo do FOD: @2.0 cy ≈ 1108 (regular) / 1114 (compact); @2.5 cy ≈ 879 / 885 lógico. Isso libera o FOD para o ícone visual da digital.

### 3.5 Zonas de gesto lisgd (parâmetros de projeto, não medidos)
- Laterais esquerda/direita: faixa 64 px físicos (~3,6 mm) → back.
- Inferior: 80 px físicos → home / recentes (swipe longo).
- Superior: 80 px físicos → notificações (esquerda/centro) e control center (direita); conflita com a barra (que recebe o toque) e com a pill no centro. Como o lisgd lê evdev, ele vê o gesto mesmo quando a barra o recebe; o risco é disparo duplo.
- `exclusive_zone` da barra reserva espaço, não bloqueia evdev.

### 3.6 Polegar (estimativa ergonômica)
- Uso com uma mão: confortável até ~45% da altura a partir da base (y > ~1492 físico). Topo (barra, pill) e canto superior oposto exigem a outra mão ou gesto de borda. Centro do FOD (y=2444) está na zona confortável.

---

## 4. Recomendação objetiva

1. **Escala 2.0** como padrão: 610x1356 lógico, alinhamento inteiro nos dois eixos, já é a referência do port pMOS/Phoc. 2.5 dá alvos maiores (mais perto de 160 dpi lógico), mas deixa 488 lógico de largura, sobra fracionária de 0,5 px e amplia fisicamente widgets da barra (pill recolhida máxima cai de ~284 para ~234 px). Reavaliar 2.5 só se o toque ficar pequeno com `ui_scale`.
2. Barra superior **thickness 51 @2.0** (102 px físicos) para cobrir o cutout; remover `media_island` do `center`.
3. **padding + margin_ends ≥ 33 lógico @2.0** nas pontas, por causa dos cantos r=106 (a confirmar visualmente).
4. Dynamic Island como `[[layer]]` overlay centrada no furo; recolhida **≤ ~284 px físicos** de largura (mín. 94), altura ~112; expandida ~900x320.
5. Lockscreen: mover login box para cima do FOD (cy ≈ 1110 lógico @2.0); ícone visual da digital em (610, 2444).
6. Stevia: medir tamanho físico informado pelo DSI; em qualquer caso o OSK cobre o FOD quando aberto (aceitável fora do lock).

## 5. Renders internos
- `renders/01-workspace-scale2.0-vs-2.5.png` — draft atual (barra t32, media_island no centro), zonas de gesto, cutout, FOD.
- `renders/02-dynamic-island-expandida-stevia-scale2.0.png` — barra t51, pill recolhida/expandida, Stevia 40 mm e linha do default 200.
- `renders/03-lockscreen-aod-fod-scale2.0.png` — AOD preto, relógio, login boxes padrão sobre o FOD e proposta acima do FOD.
