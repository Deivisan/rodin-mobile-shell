#!/usr/bin/env python3
"""Auditoria geométrica determinística do POCO X7 Pro (rodin), painel DSI-1 1220x2712.

Uso:
  python3 check_layout_1220x2712.py            # roda checks, grava report.json/report.txt e PNGs
  python3 check_layout_1220x2712.py --no-render
  python3 check_layout_1220x2712.py --umbriel-config ../configs/umbriel/config.mobile.toml \
      --noctalia-config ../configs/noctalia/config.mobile.toml   # avalia as configs reais (não grava relatório)

Convenções:
  - Toda a geometria de hardware é definida em PX FÍSICOS (1220x2712), retângulos
    semiabertos [x0, x1) x [y0, y1).
  - Coordenadas lógicas = físico / escala. Tamanho lógico do output no Umbriel
    v1.1.0 = ceil(físico / escala)  [src/output/output.cpp:1876-1877].
  - Elementos de UI do Noctalia/Stevia são definidos em PX LÓGICOS e convertidos
    para físicos multiplicando pela escala.
  - Severidades: FAIL (quebra de encaixe/uso), WARN (risco/decisão), INFO, OK.
  - Exit code 0 sempre que a execução completa (os achados ficam no relatório);
    use --strict para sair com 1 se houver FAIL.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from dataclasses import dataclass, asdict

HERE = os.path.dirname(os.path.abspath(__file__))
RENDERS = os.path.join(HERE, "renders")

# ---------------------------------------------------------------- hardware
PW, PH = 1220, 2712                 # painel DSI-1
DIAG_IN = 6.67                     # especificação comercial (POCO X7 Pro)
CUTOUT = (571, 0, 649, 102)         # 78x102, topo central [parity §1, gmobile panel]
FOD = (505, 2339, 715, 2549)        # (505,2339) 210x210, centro (610,2444) [DT touch]
CORNER_R = 106                     # overlay Android FrameworksResOverlayRodin (não DT)
SCALES = (2.0, 2.5, 3.0)

PPI = math.hypot(PW, PH) / DIAG_IN
PX_PER_MM = PPI / 25.4

# ---------------------------------------------------------------- UI (lógico)
BAR_THICKNESS_DRAFT = 32           # drafts/noctalia/config.mobile.toml
BAR_PADDING = 8
BAR_SPACING = 6
BAR_FONT = 14                      # Style::fontSizeBody
UI_SCALE = 1.0

# Stevia (refs/stevia): default 200 lógico; auto-portrait alvo 40 mm físicos
STEVIA_DEFAULT_LOGICAL = 200
STEVIA_TARGET_MM = 40

# Zonas de gesto lisgd (parâmetro de projeto, não medido)
EDGE_ZONE_PHYS = 64                # ~3.6 mm
BOTTOM_GESTURE_PHYS = 80           # ~4.6 mm
TOP_GESTURE_PHYS = 80

# Dynamic Island proposta (px físicos), centrada em x=610
PILL_COLLAPSED = dict(w=340, h=112, top=0)
PILL_EXPANDED = dict(w=900, h=320, top=0)
PILL_BELOW_GAP = 12                # pill "abaixo do cutout": top = 102 + gap

# Lockscreen Noctalia v5.8.0 (lock_surface.cpp:1381): panelY = sh - panelHeight - 84
LOCK_BOTTOM_GAP = 84
LOCK_REGULAR_H = 16 * 2 + 38 + 12  # pad + controlHeight + spaceMd = 82
LOCK_COMPACT_H = 16 * 2 + 38       # 70


def logical_size(scale: float) -> tuple[int, int]:
    return math.ceil(PW / scale), math.ceil(PH / scale)


def mm(px: float) -> float:
    return px / PX_PER_MM


@dataclass
class Rect:
    name: str
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def w(self):
        return self.x1 - self.x0

    @property
    def h(self):
        return self.y1 - self.y0

    def overlaps(self, o: "Rect") -> bool:
        return self.x0 < o.x1 and o.x0 < self.x1 and self.y0 < o.y1 and o.y0 < self.y1

    def overlap_area(self, o: "Rect") -> float:
        w = min(self.x1, o.x1) - max(self.x0, o.x0)
        h = min(self.y1, o.y1) - max(self.y0, o.y0)
        return max(0.0, w) * max(0.0, h)

    def contains(self, o: "Rect") -> bool:
        return self.x0 <= o.x0 and self.y0 <= o.y0 and self.x1 >= o.x1 and self.y1 >= o.y1

    def r(self, n=1):
        return tuple(round(v, n) for v in (self.x0, self.y0, self.x1, self.y1))


def R(name, t) -> Rect:
    return Rect(name, *t)


def centered(name, w, h, top, cx=PW / 2) -> Rect:
    return Rect(name, cx - w / 2, top, cx + w / 2, top + h)


def outside_rounded_corner(x, y, r=CORNER_R) -> bool:
    """True se o ponto físico cai fora do vidro por causa do canto arredondado."""
    cx = r if x < r else (PW - r if x > PW - r else None)
    cy = r if y < r else (PH - r if y > PH - r else None)
    if cx is None or cy is None:
        return False
    return math.hypot(x - cx, y - cy) > r


def rect_corner_clip_samples(rect: Rect, step=2) -> int:
    n = 0
    y = rect.y0
    while y < rect.y1:
        x = rect.x0
        while x < rect.x1:
            if outside_rounded_corner(x + 0.5, y + 0.5):
                n += 1
            x += step
        y += step
    return n


# ---------------------------------------------------------------- texto
def _font(px: int):
    from PIL import ImageFont
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def text_w(s: str, logical_px: float, scale: float) -> float:
    """Largura estimada do texto em px físicos (fonte DejaVu; Noctalia usa a fonte do sistema)."""
    f = _font(max(1, int(round(logical_px * scale))))
    return float(f.getlength(s))


# ---------------------------------------------------------------- modelo de layout
def bar_rect(scale, thickness=BAR_THICKNESS_DRAFT) -> Rect:
    return Rect(f"bar_top_t{thickness}", 0, 0, PW, thickness * scale)


def bar_widgets(scale, thickness=BAR_THICKNESS_DRAFT):
    """Estimativa das caixas dos widgets da barra do draft (start/center/end).
    Larguras de ícone ~ altura de conteúdo; texto medido com DejaVu."""
    s = scale
    content_h = (thickness - 8) * s
    y0 = (thickness * s - content_h) / 2
    y1 = y0 + content_h
    # Noctalia: ícones de barra ~ clamp(thickness-10, 16, 40) lógicos (tray_menu.cpp:138 como referência)
    icon = max(16, min(40, thickness - 10)) * s
    out = {}
    x = BAR_PADDING * s
    out["launcher"] = Rect("launcher", x, y0, x + icon, y1)
    x += icon + BAR_SPACING * s
    ws = 3 * icon * 0.8 + 2 * 4 * s  # 3 workspaces
    out["workspaces"] = Rect("workspaces", x, y0, x + ws, y1)
    x += ws + BAR_SPACING * s
    cw = text_w("23:59", BAR_FONT * UI_SCALE, s) + 12 * s
    out["clock"] = Rect("clock", x, y0, x + cw, y1)
    # end: battery(icon+"100%"), volume(icon), notifications(icon), session(icon)
    x = PW - BAR_PADDING * s
    for name, w in (("session", icon),
                    ("notifications", icon),
                    ("volume", icon),
                    ("battery", icon + text_w("100%", BAR_FONT * UI_SCALE, s) + 4 * s)):
        out[name] = Rect(name, x - w, y0, x, y1)
        x -= w + BAR_SPACING * s
    # center: media_island (widget de barra). Largura estimada: ícone + título até 24 chars
    mw = icon + text_w("Artista - Título da faixa", BAR_FONT * UI_SCALE, s) + 16 * s
    out["media_island"] = centered("media_island", mw, content_h, y0)
    return out


def stevia_models(scale):
    lw, lh = logical_size(scale)
    auto_phys = STEVIA_TARGET_MM * PX_PER_MM
    return {
        "stevia_default200_mm_desconhecido": STEVIA_DEFAULT_LOGICAL * scale,
        "stevia_auto_portrait_40mm": auto_phys,
        "conservador_35pct": 0.35 * PH,
    }


def lock_login_box(scale, layout="regular"):
    lw, lh = logical_size(scale)
    h = LOCK_REGULAR_H if layout == "regular" else LOCK_COMPACT_H
    y = max(16, lh - h - LOCK_BOTTOM_GAP)
    if layout == "regular":
        w = min(lw - 32, 810)
    else:
        w = min(lw - 32, 400)
    x = round((lw - w) / 2)
    return Rect(f"lock_login_{layout}", x * scale, y * scale, (x + w) * scale, (y + h) * scale)


# ---------------------------------------------------------------- checks
class Report:
    def __init__(self):
        self.items = []

    def add(self, sev, cid, msg, **data):
        self.items.append(dict(severity=sev, id=cid, message=msg, **data))

    def count(self, sev):
        return sum(1 for i in self.items if i["severity"] == sev)


def run_checks() -> Report:
    rep = Report()
    cut = R("cutout", CUTOUT)
    fod = R("fod", FOD)

    # 1. escalas / arredondamento
    for s in SCALES:
        lw, lh = logical_size(s)
        exact_w, exact_h = PW / s, PH / s
        frac = (abs(exact_w - round(exact_w)) > 1e-9) or (abs(exact_h - round(exact_h)) > 1e-9)
        over_w, over_h = lw * s - PW, lh * s - PH
        rep.add("WARN" if frac else "OK", f"scale.{s}.integral",
                f"scale {s}: lógico {lw}x{lh} (exato {exact_w:.3f}x{exact_h:.3f}); "
                f"sobra lógica*escala além do painel: {over_w:.2f}x{over_h:.2f} px físicos"
                + ("; escala não representável em 1/120 do wp_fractional_scale" if abs(s * 120 - round(s * 120)) > 1e-9 else ""),
                logical=[lw, lh], exact=[exact_w, exact_h], overshoot_phys=[over_w, over_h],
                fractional_protocol_units=s * 120)
        lp = PPI / s
        rep.add("INFO", f"scale.{s}.density",
                f"scale {s}: {lp:.1f} px lógicos/pol; 48dp Android (7,62 mm) = {7.62 * PX_PER_MM / s:.1f} px lógicos; "
                f"1 px lógico = {mm(s):.3f} mm")

    # 2. barra x cutout
    for s in SCALES[:2]:
        for t in (BAR_THICKNESS_DRAFT, 34):
            b = bar_rect(s, t)
            below = cut.y1 - b.y1
            need = math.ceil(cut.y1 / s - 1e-9)
            if below > 0:
                rep.add("FAIL", f"bar.t{t}.s{s}.cutout_vertical",
                        f"barra thickness {t} lógico @scale {s} = {b.y1:.0f} px físicos < cutout 102: "
                        f"o furo invade {below:.0f} px físicos ({below / s:.1f} lógicos) da área de apps; "
                        f"thickness mínimo para cobrir o cutout = {need}",
                        bar_phys_h=b.y1, min_thickness=need)
            else:
                rep.add("OK", f"bar.t{t}.s{s}.cutout_vertical", f"barra cobre o cutout (altura {b.y1:.0f})")
        need = math.ceil(cut.y1 / s - 1e-9)
        b = bar_rect(s, need)
        rep.add("INFO", f"bar.cover.s{s}",
                f"scale {s}: barra que cobre o cutout: thickness {need} lógico = {need * s:.1f} px físicos "
                f"({mm(need * s):.2f} mm); reserva {need * s / PH * 100:.1f}% da altura")

    # 3. widgets da barra x cutout x cantos
    for s in SCALES[:2]:
        for t in (BAR_THICKNESS_DRAFT, math.ceil(cut.y1 / s - 1e-9)):
            ws = bar_widgets(s, t)
            b = bar_rect(s, t)
            for name, w in ws.items():
                if w.overlaps(cut):
                    rep.add("FAIL", f"widget.{name}.t{t}.s{s}.cutout",
                            f"@scale {s} barra t{t}: '{name}' {w.r()} sobrepõe o cutout {cut.r()} "
                            f"({w.overlap_area(cut):.0f} px² físicos)")
            clipped = [n for n, w in ws.items() if rect_corner_clip_samples(w) > 0]
            if clipped:
                rep.add("WARN", f"widget.corner.t{t}.s{s}",
                        f"@scale {s} barra t{t}: widgets com parte fora do canto arredondado (r={CORNER_R}): {clipped}",
                        boxes={n: ws[n].r() for n in clipped})
            else:
                rep.add("OK", f"widget.corner.t{t}.s{s}", f"@scale {s} barra t{t}: nenhum widget cortado pelos cantos")
            # folga horizontal entre start/end e cutout
            left_gap = cut.x0 - ws["clock"].x1
            right_gap = ws["battery"].x0 - cut.x1
            sev = "OK" if min(left_gap, right_gap) >= 16 else ("WARN" if min(left_gap, right_gap) >= 0 else "FAIL")
            rep.add(sev, f"widget.sidegap.t{t}.s{s}",
                    f"@scale {s} barra t{t}: folga clock→cutout {left_gap:.0f} px fís, cutout→battery {right_gap:.0f} px fís",
                    boxes={n: w.r() for n, w in ws.items()})

    # 4. Dynamic Island
    for s in SCALES[:2]:
        pc = centered("pill_collapsed", PILL_COLLAPSED["w"], PILL_COLLAPSED["h"], PILL_COLLAPSED["top"])
        pe = centered("pill_expanded", PILL_EXPANDED["w"], PILL_EXPANDED["h"], PILL_EXPANDED["top"])
        for p in (pc, pe):
            ok = p.contains(cut) and p.x0 >= 0 and p.x1 <= PW
            rep.add("OK" if ok else "FAIL", f"pill.{p.name}.s{s}.contains_cutout",
                    f"{p.name} {p.r()} {'contém' if p.contains(cut) else 'NÃO contém'} o cutout; "
                    f"em lógico @{s}: x {p.x0 / s:.1f}..{p.x1 / s:.1f}, y {p.y0 / s:.1f}..{p.y1 / s:.1f}")
        # pill abaixo do cutout
        pb = centered("pill_below", PILL_COLLAPSED["w"], 72, cut.y1 + PILL_BELOW_GAP)
        rep.add("INFO", f"pill.below.s{s}",
                f"pill abaixo do cutout {pb.r()} físico; @{s} lógico y {pb.y0 / s:.1f}..{pb.y1 / s:.1f}")
        # pill x barra: se a barra for mais baixa que a pill, a pill vaza para apps; widgets laterais
        for t in (BAR_THICKNESS_DRAFT, math.ceil(cut.y1 / s - 1e-9)):
            ws = bar_widgets(s, t)
            for p in (pc, pe):
                hit = [n for n, w in ws.items() if w.overlaps(p)]
                if hit:
                    rep.add("FAIL" if p is pc else "WARN", f"pill.{p.name}.bar_t{t}.s{s}",
                            f"@scale {s} barra t{t}: {p.name} sobrepõe widgets {hit}")
                else:
                    rep.add("OK", f"pill.{p.name}.bar_t{t}.s{s}", f"@scale {s} barra t{t}: {p.name} não toca widgets laterais")
        # pill x gesto superior
        rep.add("INFO", f"pill.top_gesture.s{s}",
                f"gesto de puxar do topo: faixa {TOP_GESTURE_PHYS} px fís; pill recolhida ocupa y 0..{pc.y1:.0f} no centro "
                f"x {pc.x0:.0f}..{pc.x1:.0f} → lisgd deve ignorar início dentro da pill ou a pill usar click_through quando ociosa")

    # 5. FOD x OSK x lockscreen x gesto inferior
    fod_bottom_gap = PH - fod.y1
    rep.add("INFO", "fod.bottom_gap",
            f"FOD termina em y={fod.y1}, {fod_bottom_gap} px fís ({mm(fod_bottom_gap):.1f} mm) acima da borda inferior; "
            f"zona de gesto inferior {BOTTOM_GESTURE_PHYS} px → folga {fod_bottom_gap - BOTTOM_GESTURE_PHYS} px")
    bg = Rect("bottom_gesture", 0, PH - BOTTOM_GESTURE_PHYS, PW, PH)
    rep.add("OK" if not bg.overlaps(fod) else "FAIL", "fod.bottom_gesture",
            "zona de gesto inferior não alcança o FOD" if not bg.overlaps(fod) else "zona de gesto inferior invade o FOD")
    for s in SCALES[:2]:
        for name, h in stevia_models(s).items():
            osk = Rect(name, 0, PH - h, PW, PH)
            if osk.contains(fod):
                rel = "cobre o FOD inteiro"
                sev = "WARN"
            elif osk.overlaps(fod):
                rel = f"cobre parte do FOD ({osk.overlap_area(fod) / (fod.w * fod.h) * 100:.0f}%)"
                sev = "WARN"
            else:
                rel = f"não alcança o FOD (folga {fod.y0 - osk.y0:.0f} px)"
                sev = "OK"
            rep.add(sev, f"osk.{name}.s{s}.fod",
                    f"@scale {s} {name}: altura {h:.0f} px fís ({h / PH * 100:.1f}%, {h / s:.1f} lógico), topo y={osk.y0:.0f}; {rel}")
            usable = osk.y0 - bar_rect(s, math.ceil(cut.y1 / s - 1e-9)).y1
            rep.add("INFO", f"osk.{name}.s{s}.usable",
                    f"@scale {s} {name}: área útil acima do OSK e abaixo da barra-que-cobre-cutout = {usable:.0f} px fís "
                    f"({usable / s:.1f} lógico, {usable / PH * 100:.1f}% da tela)")
        for layout in ("regular", "compact"):
            lb = lock_login_box(s, layout)
            ov = lb.overlap_area(fod)
            rep.add("FAIL" if ov > 0 else "OK", f"lock.{layout}.s{s}.fod",
                    f"@scale {s} login box {layout} {lb.r()} físico "
                    + (f"SOBREPÕE o FOD em {ov / (fod.w * fod.h) * 100:.0f}% da área do FOD" if ov > 0 else "não sobrepõe o FOD"),
                    login_box=lb.r(), fod=fod.r())
            if layout == "regular":
                lw, lh = logical_size(s)
                if lw - 32 < 720:
                    rep.add("WARN", f"lock.regular.s{s}.width",
                            f"@scale {s}: layout regular do login box tem largura mínima nominal 720 lógico, "
                            f"mas a tela tem {lw} lógico → largura efetiva {lw - 32} (defaultPanelWidth usa min())")

    # 5b. propostas derivadas (layout recomendado)
    for s in SCALES[:2]:
        t = math.ceil(cut.y1 / s - 1e-9)
        ws = bar_widgets(s, t)
        half = min(PW / 2 - ws["clock"].x1, ws["battery"].x0 - PW / 2)
        maxw = 2 * half - 16
        rep.add("INFO", f"proposal.pill_collapsed_max_w.s{s}",
                f"@scale {s} barra t{t} sem media_island no centro: pill recolhida pode ter até {maxw:.0f} px fís "
                f"({maxw / s:.1f} lógico) sem tocar clock/battery (estimados); mínimo para conter o cutout = {cut.w + 16} px fís",
                max_w_phys=maxw)
        for tt in (BAR_THICKNESS_DRAFT, t):
            yt = bar_widgets(s, tt)["launcher"].y0
            bx = CORNER_R - math.sqrt(max(0.0, CORNER_R ** 2 - (CORNER_R - yt) ** 2))
            pad_need = math.ceil(bx / s)
            rep.add("INFO", f"proposal.corner_inset.t{tt}.s{s}",
                    f"@scale {s} barra t{tt}: no topo dos widgets (y={yt:.1f}) o canto r={CORNER_R} corta até x={bx:.1f} px fís "
                    f"→ padding+margin_ends mínimo ≈ {pad_need} lógico para o ícone inteiro ficar no vidro "
                    f"(draft usa padding {BAR_PADDING}, margin_ends 0)")
        for layout in ("regular", "compact"):
            lb = lock_login_box(s, layout)
            top = fod.y0 - 40 - lb.h
            cy_phys = top + lb.h / 2
            rep.add("INFO", f"proposal.lock.{layout}.s{s}",
                    f"@scale {s}: mover login box {layout} para cima do FOD: y {top:.0f}..{top + lb.h:.0f} fís; "
                    f"widget login_box cy ≈ {cy_phys / s:.1f} lógico (padrão cy implícito deixa a caixa em y {lb.y0:.0f}..{lb.y1:.0f})")

    # 6. área útil sem OSK
    for s in SCALES[:2]:
        lw, lh = logical_size(s)
        t = math.ceil(cut.y1 / s - 1e-9)
        rep.add("INFO", f"usable.s{s}",
                f"scale {s}: tela lógica {lw}x{lh}; com barra t{t} sobra {lh - t} lógico de altura para apps "
                f"({(lh - t) * s:.0f} px fís)")

    # 7. alcance do polegar (estimativa ergonômica)
    rep.add("INFO", "thumb.reach",
            f"alcance de polegar (estimativa, 1 mão): confortável até ~{PH * 0.45:.0f} px fís acima da base "
            f"(y>{PH - PH * 0.45:.0f}); topo e canto oposto exigem troca de mão. FOD centro y=2444 está na zona confortável.")
    return rep


# ---------------------------------------------------------------- renders
def render_all(rep: Report):
    from PIL import Image, ImageDraw
    os.makedirs(RENDERS, exist_ok=True)
    font = _font(26)
    small = _font(22)
    COL = dict(bg=(18, 18, 22), screen=(30, 30, 38), cut=(0, 0, 0), cutline=(255, 80, 80),
               fod=(80, 200, 255), bar=(60, 60, 90), widget=(120, 120, 170), pill=(10, 10, 10),
               pillline=(255, 200, 60), osk=(70, 90, 70), gesture=(255, 120, 200), lock=(200, 160, 80),
               corner=(255, 255, 255), txt=(235, 235, 235))

    def base(title):
        img = Image.new("RGB", (PW, PH), COL["bg"])
        d = ImageDraw.Draw(img, "RGBA")
        # máscara de cantos: desenha tela e escurece fora dos cantos
        d.rounded_rectangle([0, 0, PW - 1, PH - 1], radius=CORNER_R, fill=COL["screen"])
        d.rounded_rectangle([0, 0, PW - 1, PH - 1], radius=CORNER_R, outline=COL["corner"], width=3)
        d.text((20, PH - 60), title, fill=COL["txt"], font=font)
        return img, d

    def hw(d, fod_label=True):
        d.rounded_rectangle([CUTOUT[0], CUTOUT[1] - 40, CUTOUT[2], CUTOUT[3]], radius=39, fill=COL["cut"],
                            outline=COL["cutline"], width=4)
        d.ellipse(FOD, outline=COL["fod"], width=5)
        d.line([610 - 20, 2444, 610 + 20, 2444], fill=COL["fod"], width=3)
        d.line([610, 2444 - 20, 610, 2444 + 20], fill=COL["fod"], width=3)
        if fod_label:
            d.text((FOD[0] - 10, FOD[3] + 8), "FOD 210x210 c(610,2444)", fill=COL["fod"], font=small)

    def zones(d):
        d.rectangle([0, 0, EDGE_ZONE_PHYS, PH], fill=COL["gesture"] + (50,))
        d.rectangle([PW - EDGE_ZONE_PHYS, 0, PW, PH], fill=COL["gesture"] + (50,))
        d.rectangle([0, PH - BOTTOM_GESTURE_PHYS, PW, PH], fill=COL["gesture"] + (70,))
        d.rectangle([0, 0, PW, TOP_GESTURE_PHYS], fill=COL["gesture"] + (40,))

    def label(d, rect, text, color, dy=-30):
        d.text((rect.x0 + 6, max(0, rect.y0 + dy)), text, fill=color, font=small)

    outs = []
    # 1) workspace 2.0 vs 2.5 lado a lado (draft atual: barra 32 + media_island no centro)
    panels = []
    for s in (2.0, 2.5):
        img, d = base(f"workspace scale {s}  lógico {logical_size(s)[0]}x{logical_size(s)[1]}")
        zones(d)
        b = bar_rect(s)
        d.rectangle([b.x0, b.y0, b.x1, b.y1], fill=COL["bar"] + (230,))
        d.line([0, b.y1, PW, b.y1], fill=(200, 200, 255), width=3)
        d.text((PW - 330, b.y1 + 6), f"barra t32 = {b.y1:.0f}px fís", fill=(200, 200, 255), font=small)
        for n, w in bar_widgets(s).items():
            col = (255, 90, 90) if w.overlaps(R("c", CUTOUT)) else COL["widget"]
            d.rectangle([w.x0, w.y0, w.x1, w.y1], outline=col, width=3)
            if n in ("clock", "battery", "media_island"):
                d.text((w.x0, w.y1 + 4 if n != "media_island" else w.y0 + 2), n, fill=col, font=small)
        # linha do fim do cutout
        d.line([0, 102, PW, 102], fill=COL["cutline"], width=2)
        d.text((20, 106), "fim do cutout y=102", fill=COL["cutline"], font=small)
        # grade lógica a cada 100 px lógicos
        k = 100
        while k * s < PW:
            d.line([k * s, PH - 110, k * s, PH - 90], fill=(150, 150, 150), width=2)
            k += 100
        hw(d)
        panels.append(img)
    combo = Image.new("RGB", (PW * 2 + 40, PH), (0, 0, 0))
    combo.paste(panels[0], (0, 0))
    combo.paste(panels[1], (PW + 40, 0))
    p = os.path.join(RENDERS, "01-workspace-scale2.0-vs-2.5.png")
    combo.save(p)
    outs.append(p)

    # 2) Dynamic Island expandida + stevia (scale 2.0, barra que cobre o cutout t51)
    s = 2.0
    img, d = base("Dynamic Island expandida + Stevia (scale 2.0, barra t51)")
    zones(d)
    t = math.ceil(102 / s)
    b = bar_rect(s, t)
    d.rectangle([b.x0, b.y0, b.x1, b.y1], fill=COL["bar"] + (230,))
    for n, w in bar_widgets(s, t).items():
        if n == "media_island":
            continue
        d.rectangle([w.x0, w.y0, w.x1, w.y1], outline=COL["widget"], width=3)
    pe = centered("pill_expanded", PILL_EXPANDED["w"], PILL_EXPANDED["h"], PILL_EXPANDED["top"])
    pc = centered("pill_collapsed", PILL_COLLAPSED["w"], PILL_COLLAPSED["h"], PILL_COLLAPSED["top"])
    d.rounded_rectangle([pe.x0, pe.y0 - 60, pe.x1, pe.y1], radius=60, fill=COL["pill"], outline=COL["pillline"], width=4)
    d.rounded_rectangle([pc.x0, pc.y0 - 40, pc.x1, pc.y1], radius=56, outline=(255, 255, 120), width=3)
    d.text((pe.x0 + 30, 170), "pill expandida 900x320", fill=COL["pillline"], font=font)
    hw(d, fod_label=False)
    models = stevia_models(s)
    h = models["stevia_auto_portrait_40mm"]
    d.rectangle([0, PH - h, PW, PH], fill=COL["osk"] + (220,))
    d.text((30, PH - h + 20), f"Stevia auto-portrait 40mm = {h:.0f}px fís", fill=COL["txt"], font=font)
    h2 = models["stevia_default200_mm_desconhecido"]
    d.line([0, PH - h2, PW, PH - h2], fill=(180, 255, 180), width=4)
    d.text((30, PH - h2 + 10), f"Stevia default 200 lógico = {h2:.0f}px fís", fill=(180, 255, 180), font=small)
    # teclas esquemáticas
    rows = 4
    kh = (h - 120) / rows
    for r_ in range(rows):
        cols = 10
        kw = PW / cols
        for c in range(cols):
            d.rounded_rectangle([c * kw + 8, PH - h + 100 + r_ * kh + 6, (c + 1) * kw - 8, PH - h + 100 + (r_ + 1) * kh - 6],
                                radius=12, outline=(160, 200, 160), width=2)
    d.text((FOD[0] - 40, FOD[1] - 36), "FOD atrás do OSK", fill=COL["fod"], font=small)
    p = os.path.join(RENDERS, "02-dynamic-island-expandida-stevia-scale2.0.png")
    img.save(p)
    outs.append(p)

    # 3) lockscreen/AOD + FOD (scale 2.0)
    s = 2.0
    img, d = base("Lockscreen/AOD + FOD (scale 2.0)")
    d.rounded_rectangle([0, 0, PW - 1, PH - 1], radius=CORNER_R, fill=(0, 0, 0))
    # relógio AOD proposto abaixo do cutout
    cf = _font(220)
    txt = "12:34"
    tw = cf.getlength(txt)
    d.text(((PW - tw) / 2, 260), txt, fill=(220, 220, 220), font=cf)
    d.text((PW / 2 - 150, 520), "sex, 25 dez", fill=(150, 150, 150), font=font)
    for layout, col in (("regular", COL["lock"]), ("compact", (120, 220, 160))):
        lb = lock_login_box(s, layout)
        d.rounded_rectangle([lb.x0, lb.y0, lb.x1, lb.y1], radius=24, outline=col, width=5)
        d.text((lb.x0 + 16, lb.y0 - 34 if layout == "regular" else lb.y0 + 12), f"login box {layout}", fill=col, font=small)
    hw(d)
    zones(d)
    # proposta: login box acima do FOD
    lb = lock_login_box(s, "compact")
    shift_top = FOD[1] - 40 - lb.h
    d.rounded_rectangle([lb.x0, shift_top, lb.x1, shift_top + lb.h], radius=24, outline=(255, 255, 255), width=3)
    d.text((lb.x0 + 16, shift_top + 12), "proposta: login acima do FOD", fill=(255, 255, 255), font=small)
    p = os.path.join(RENDERS, "03-lockscreen-aod-fod-scale2.0.png")
    img.save(p)
    outs.append(p)
    return outs


def geometry_table():
    rows = []
    feats = {
        "painel": (0, 0, PW, PH),
        "cutout": CUTOUT,
        "fod": FOD,
    }
    for s in SCALES:
        lw, lh = logical_size(s)
        for n, (x0, y0, x1, y1) in feats.items():
            rows.append(dict(scale=s, feature=n, physical=[x0, y0, x1, y1],
                             logical=[round(x0 / s, 2), round(y0 / s, 2), round(x1 / s, 2), round(y1 / s, 2)],
                             logical_screen_ceil=[lw, lh]))
        rows.append(dict(scale=s, feature="corner_r", physical=CORNER_R, logical=round(CORNER_R / s, 2)))
    return rows


# ---------------------------------------------------------------- avaliação das configs do repositório
def _toml_load(path):
    import tomllib
    with open(path, "rb") as f:
        return tomllib.load(f)


def check_configs(umbriel_path, noctalia_path) -> Report:
    """Avalia as configs mobile reais (não o draft fixo acima) contra a geometria do rodin."""
    rep = Report()
    cut = R("cutout", CUTOUT)
    fod = R("fod", FOD)
    umb = _toml_load(umbriel_path)
    noc = _toml_load(noctalia_path)

    out = umb.get("output", {}).get("DSI-1", {})
    scale = float(out.get("scale", 1.0))
    lw, lh = logical_size(scale)
    exact = (abs(PW / scale - round(PW / scale)) < 1e-9) and (abs(PH / scale - round(PH / scale)) < 1e-9)
    rep.add("OK" if exact else "WARN", "cfg.umbriel.scale",
            f"output.DSI-1 scale {scale}: lógico {lw}x{lh} (exato {PW / scale:.3f}x{PH / scale:.3f})",
            scale=scale)

    bar = noc.get("bar", {}).get("main", {})
    t = float(bar.get("thickness", 34))
    pad = float(bar.get("padding", 8))
    me = bar.get("margin_ends", 0)
    if isinstance(me, str):  # "10%" etc.: trata como 0 px e avisa
        rep.add("WARN", "cfg.bar.margin_ends_unit", f"margin_ends {me!r} não é px; considerado 0")
        me = 0
    me = float(me)
    center = list(bar.get("center", []))
    start = list(bar.get("start", []))
    end = list(bar.get("end", []))

    b = bar_rect(scale, t)
    below = cut.y1 - b.y1
    need = math.ceil(cut.y1 / scale - 1e-9)
    rep.add("FAIL" if below > 0 else "OK", "cfg.bar.cutout_vertical",
            f"barra thickness {t:g} lógico = {b.y1:.0f} px físicos vs cutout até 102"
            + (f": furo invade {below:.0f} px físicos; mínimo {need}" if below > 0 else ": cobre o cutout"))

    # widgets: mesma estimativa de bar_widgets(), mas com padding/margin_ends/center da config
    global BAR_PADDING
    saved = BAR_PADDING
    BAR_PADDING = pad + me
    try:
        ws = bar_widgets(scale, t)
    finally:
        BAR_PADDING = saved
    if "media_island" not in center:
        ws.pop("media_island", None)
    for name in list(ws):
        if name != "media_island" and name not in start and name not in end:
            ws.pop(name, None)
    for name, w in ws.items():
        if w.overlaps(cut):
            rep.add("FAIL", f"cfg.widget.{name}.cutout", f"'{name}' {w.r()} sobrepõe o cutout {cut.r()}")
    if "media_island" in center:
        rep.add("WARN", "cfg.bar.center", f"center = {center}")
    else:
        rep.add("OK", "cfg.bar.center", f"center = {center}: nenhum widget de barra no centro sob o cutout")
    clipped = [n for n, w in ws.items() if rect_corner_clip_samples(w) > 0]
    rep.add("WARN" if clipped else "OK", "cfg.widget.corner",
            f"padding {pad:g} + margin_ends {me:g} = {pad + me:g} lógico; widgets cortados pelos cantos (r={CORNER_R}): {clipped or 'nenhum'}")
    if "clock" in ws and "battery" in ws:
        lg, rg_ = cut.x0 - ws["clock"].x1, ws["battery"].x0 - cut.x1
        sev = "OK" if min(lg, rg_) >= 16 else ("WARN" if min(lg, rg_) >= 0 else "FAIL")
        rep.add(sev, "cfg.widget.sidegap", f"folga clock→cutout {lg:.0f} px fís, cutout→battery {rg_:.0f} px fís")

    # Dynamic Island: tamanho real da pill recolhida em plugins/noctalia/dynamic-island/layer.luau
    #   h = max(holeH, 18); w = holeW + 2*max(10, h*0.45)   (lógicos)
    enabled = noc.get("plugins", {}).get("enabled", [])
    hole_w = (cut.x1 - cut.x0) / scale
    hole_h = cut.y1 / scale
    ph = max(hole_h, 18)
    pw = hole_w + 2 * max(10, ph * 0.45)
    pill = centered("pill_collapsed_plugin", pw * scale, ph * scale, 0)
    if "rodin/dynamic-island" in enabled:
        ok = pill.contains(cut)
        rep.add("OK" if ok else "FAIL", "cfg.pill.contains_cutout",
                f"pill recolhida do plugin {pw:.2f}x{ph:.2f} lógico = {pw * scale:.1f}x{ph * scale:.1f} px fís {pill.r()} "
                f"{'contém' if ok else 'NÃO contém'} o cutout; limite de projeto ~284x112 px fís")
        rep.add("OK" if (pw * scale <= 284 and ph * scale <= 112) else "FAIL", "cfg.pill.envelope",
                f"pill recolhida {pw * scale:.1f}x{ph * scale:.1f} px fís vs envelope 284x112")
        hit = [n for n, w in ws.items() if w.overlaps(pill)]
        rep.add("FAIL" if hit else "OK", "cfg.pill.widgets",
                f"pill recolhida {'sobrepõe widgets ' + str(hit) if hit else 'não toca widgets laterais da barra'}")
        if pill.y1 > b.y1:
            rep.add("WARN", "cfg.pill.below_bar", f"pill termina em y={pill.y1:.0f}, abaixo da barra ({b.y1:.0f})")
    else:
        rep.add("INFO", "cfg.pill.disabled", "rodin/dynamic-island não está em [plugins].enabled")

    # Lockscreen login box
    lsw = noc.get("lockscreen_widgets", {})
    boxes = {k: v for k, v in lsw.get("widget", {}).items() if v.get("type") == "login_box"}
    if not boxes:
        for layout in ("regular", "compact"):
            lb = lock_login_box(scale, layout)
            ov = lb.overlap_area(fod)
            rep.add("FAIL" if ov > 0 else "OK", f"cfg.lock.default.{layout}.fod",
                    f"sem login_box configurado: posição padrão {layout} {lb.r()} "
                    + (f"sobrepõe o FOD em {ov / (fod.w * fod.h) * 100:.0f}%" if ov > 0 else "não sobrepõe o FOD"))
    for wid, w in boxes.items():
        layout = w.get("settings", {}).get("layout", "regular")
        h = LOCK_REGULAR_H if layout == "regular" else LOCK_COMPACT_H
        if layout == "regular":
            width = min(lw - 32, 810)
        else:
            width = min(lw - 32, 400)
        cx = float(w.get("cx", lw / 2))
        cy = float(w.get("cy", lh - h / 2 - LOCK_BOTTOM_GAP))
        x0 = max(16, min(cx - width / 2, lw - width - 16))
        y0 = max(16, min(cy - h / 2, lh - h - 16))
        lb = Rect(wid, x0 * scale, y0 * scale, (x0 + width) * scale, (y0 + h) * scale)
        ov = lb.overlap_area(fod)
        rep.add("FAIL" if ov > 0 else "OK", f"cfg.lock.{wid}.fod",
                f"login_box '{wid}' layout {layout} cx {cx:g} cy {cy:g}: {lb.r()} físico "
                + (f"SOBREPÕE o FOD em {ov / (fod.w * fod.h) * 100:.0f}%" if ov > 0
                   else f"não sobrepõe o FOD (folga vertical {fod.y0 - lb.y1:.0f} px fís)"))

    # Brilho
    br = noc.get("brightness", {}).get("monitor", {}).get("DSI-1", {})
    dev = br.get("backlight_device", "")
    rep.add("OK" if dev.startswith("/sys/class/leds/") else "WARN", "cfg.brightness.dsi1",
            f"[brightness.monitor.DSI-1] backend={br.get('backend')!r} backlight_device={dev!r}"
            + ("" if dev.startswith("/sys/class/leds/") else " (rodin expõe o brilho como LED lcd-backlight)"))
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--umbriel-config", help="config mobile do Umbriel (avalia as configs reais)")
    ap.add_argument("--noctalia-config", help="config mobile do Noctalia (avalia as configs reais)")
    a = ap.parse_args()
    if a.umbriel_config or a.noctalia_config:
        if not (a.umbriel_config and a.noctalia_config):
            ap.error("--umbriel-config e --noctalia-config devem ser usados juntos")
        rep = check_configs(a.umbriel_config, a.noctalia_config)
        print(f"configs: {a.umbriel_config} | {a.noctalia_config}")
        print("resumo: " + ", ".join(f"{k}={rep.count(k)}" for k in ("FAIL", "WARN", "OK", "INFO")))
        for i in rep.items:
            print(f"[{i['severity']}] {i['id']}: {i['message']}")
        return 1 if (a.strict and rep.count("FAIL")) else 0
    rep = run_checks()
    outs = [] if a.no_render else render_all(rep)
    data = dict(panel=[PW, PH], ppi=round(PPI, 2), px_per_mm=round(PX_PER_MM, 4),
                size_mm=[round(PW / PX_PER_MM, 2), round(PH / PX_PER_MM, 2)],
                geometry=geometry_table(), checks=rep.items, renders=outs,
                summary={k: rep.count(k) for k in ("FAIL", "WARN", "OK", "INFO")})
    with open(os.path.join(HERE, "report.json"), "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    lines = [f"painel {PW}x{PH}  ppi={PPI:.2f}  {PX_PER_MM:.3f} px/mm  {PW / PX_PER_MM:.1f}x{PH / PX_PER_MM:.1f} mm",
             "resumo: " + ", ".join(f"{k}={v}" for k, v in data["summary"].items()), ""]
    for g in data["geometry"]:
        lines.append(f"  scale {g['scale']}: {g['feature']} físico {g['physical']} lógico {g['logical']}")
    lines.append("")
    for i in rep.items:
        lines.append(f"[{i['severity']}] {i['id']}: {i['message']}")
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "report.txt"), "w") as f:
        f.write(txt)
    sys.stdout.write(txt)
    for p in outs:
        print("render:", p)
    if a.strict and rep.count("FAIL"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
