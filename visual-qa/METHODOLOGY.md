# METHODOLOGY — QA visual/geométrico determinístico do rodin (1220x2712)

Protocolo reutilizável em 3 camadas. Regra: **medir antes de afirmar**; cada camada só começa quando a anterior passa.

## Camada 1 — Auditoria matemática/geométrica (sempre, no box)

Quando rodar: qualquer mudança de barra (thickness, padding, margin_ends, widgets start/center/end), escala, cutout, pill, FOD, OSK, lockscreen, zonas de gesto.

    cd visual-qa   # raiz do repositório
    python3 check_layout_1220x2712.py            # report.txt, report.json, renders/*.png
    python3 check_layout_1220x2712.py --strict   # exit 1 se houver FAIL
    python3 check_layout_1220x2712.py --no-render

- Determinístico: duas execuções seguidas geraram SHA256 idênticos de `report.json` e dos 3 PNGs (verificado em 2026-12-25).
- Parâmetros ficam no topo do script (hardware, barra, pill, Stevia, zonas). Mudou a config → mudar o parâmetro, rodar, comparar `report.txt`.
- Critérios:
  - FAIL: furo invade área de app; widget central sobre o furo; pill recolhida sobre widget; login box sobre FOD; pill fora do topo/sem conter cutout.
  - WARN: escala não inteira; widget cortado por canto; OSK cobrindo FOD; login box mais largo que a tela.
  - INFO: valores derivados/propostas.
- Inspeção dos renders: abrir cada PNG e conferir se a linha "fim do cutout y=102" está abaixo/acima da barra, se a pill contém o furo, se o FOD está atrás do OSK/login. A imagem é conferência da conta, não substitui a conta.
- Limites: larguras de widgets da barra são **estimadas** (DejaVu, ícone ≈ clamp(thickness-10,16,40) lógico); raio de canto 106 vem do overlay Android; zonas lisgd são parâmetros de projeto.

## Camada 2 — Screenshot real do Umbriel + Noctalia headless (CI `ubuntu-24.04-arm` ou `deivihome` livre)

Objetivo: ver o pixel real produzido pelo compositor/shell (fonte, clipping de texto, blur fracionário, regiões de input), sem tocar no aparelho. **Ainda não executada** nesta rodada.

Pré-condições: binários `umbriel` v1.1.0 e `noctalia` v5.8.0 do artefato CI; `grim`; `wlr-randr` opcional. Não competir com builds pesados no `deivihome`.

    export XDG_RUNTIME_DIR=$(mktemp -d) && chmod 700 "$XDG_RUNTIME_DIR"
    export WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1
    export WLR_RENDERER=gles2                 # umbrielfx é GLES2-only
    export LIBGL_ALWAYS_SOFTWARE=1            # SOMENTE QA visual (llvmpipe); nunca no rodin
    export WLR_LIBINPUT_NO_DEVICES=1
    # saída headless chama-se HEADLESS-1: copiar o bloco [output.DSI-1] para [output.HEADLESS-1]
    umbriel -c qa/umbriel.headless.toml > qa/umbriel.log 2>&1 &
    sleep 2
    export WAYLAND_DISPLAY=$(ls "$XDG_RUNTIME_DIR" | grep -E '^wayland-[0-9]+$' | head -1)
    wlr-randr --output HEADLESS-1 --custom-mode 1220x2712@60 --scale 2.0
    noctalia -c qa/noctalia.mobile.toml > qa/noctalia.log 2>&1 &
    sleep 3
    grim -o HEADLESS-1 qa/shot-scale2.0.png
    wlr-randr --output HEADLESS-1 --scale 2.5 && sleep 1 && grim -o HEADLESS-1 qa/shot-scale2.5.png

Notas:
- O backend headless do wlroots normalmente inicia em 1280x720; o modo 1220x2712 depende de modo customizado via `wlr-randr`. Se não aceitar, registrar o tamanho real (`identify`) e escalar a análise.
- Headless não tem DRM; se o Umbriel exigir sessão libseat, registrar a falha (não contornar com privilégio).
- Repetir com Stevia aberto (focar um campo text-input, ex. `foot`) e com lock (`noctalia msg session lock`).
- No CI arm, llvmpipe precisa estar disponível (mesa de software); isso não diz nada sobre o Mali.

Validações sobre o screenshot (automatizáveis com Pillow):
1. **Dimensão**: PNG deve ser 1220x2712.
2. **Geometria**: sobrepor as máscaras da Camada 1 (cutout, FOD, cantos) e medir a borda inferior real da barra (transição de cor por linha) → comparar com `thickness × escala`.
3. **Text clipping**: recortar cada widget das pontas e verificar pixels de glifo encostando no limite do canto arredondado ou cortados.
4. **Fractional blur (2.5)**: comparar bordas de 1 px e texto entre 2.0 e 2.5; procurar serrilhado/meio pixel na última linha (sobra de 0,5 px) e em divisórias.
5. **Input regions**: `click_through` da pill e área fora dela não aparecem no screenshot; validar com cliente de teste que registra toque (`WAYLAND_DEBUG=1`) ou, no aparelho, com `libinput debug-events` + log do app. Pendente se não houver injeção de touch no headless.
6. Diff entre execuções: `compare -metric AE` (ImageMagick) contra baseline aprovado.

## Camada 3 — Checklist final no `rodin-arch` (somente com autorização explícita)

Nada aqui é executado sem OK do Deivison. Sem flash, reboot, troca de slot ou escrita em UFS/GPT. Não parar `rodin-archcon.service` sem OK (decisão #6).

- [ ] Inventário passivo: `cat /sys/class/drm/card0-DSI-1/modes`, tamanho físico em mm do conector (decide Stevia 200 lógico vs 40 mm), `ls /sys/class/leds`, `/sys/class/backlight`.
- [ ] Sessão Umbriel + Noctalia em `DSI-1`, `scale = 2.0`; `umbriel outputs` → conferir `logical_size` 610x1356.
- [ ] Screenshot real (`grim`) e mesma análise da Camada 2 (barra vs cutout, cantos, pill, FOD).
- [ ] Foto da tela física (câmera externa) para confirmar raio de canto e posição real do furo vs overlay.
- [ ] Toque: alvos das pontas da barra dentro do vidro; gestos lisgd nas bordas sem disparo duplo.
- [ ] Stevia: altura real, área útil do `foot`, FOD coberto.
- [ ] Lockscreen: posição do login box vs FOD; teclado no lock (lock fora do text-input-v3).
- [ ] Brilho: `noctalia msg brightness-list-backlight-devices` (LED vs backlight).
- [ ] Repetir com `scale = 2.5` só para comparação.
- [ ] Registrar consumo/IRQ do Goodix durante AOD por software.
