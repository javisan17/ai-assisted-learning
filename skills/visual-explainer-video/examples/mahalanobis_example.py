#!/usr/bin/env python3
"""
Minimal working example demonstrating how to build a 3Blue1Brown-style
explainer video using `_agents/skills/visual-explainer-video/scripts/video_engine.py` (v2):
- Spanish tildes in both narration (proper edge-tts pronunciation) and on-screen text
- PlotCanvas (RGBA glow points, warped grid, pill labels, in-plot LaTeX)
- PanelBuilder (word-wrap, LaTeX cards, progressive bullets, overflow detection)
- Fast `--qa-only` mode before full MP4 export
"""

import argparse
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ENGINE_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(ENGINE_DIR))

import video_engine as ve

SCENES = [
    ve.SceneSpec(
        id="s1_correlacion",
        header_label="1 / 2 · correlación y elipse",
        narration=(
            "Cuando dos variables están muy correlacionadas, la nube de datos forma una elipse inclinada "
            "y los círculos euclídeos engañan al medir qué punto es realmente atípico."
        ),
        pad_seconds=0.55,
    ),
    ve.SceneSpec(
        id="s2_blanqueado",
        header_label="2 / 2 · rotar y blanquear",
        narration=(
            "La distancia de Mahalanobis rota el espacio hacia los ejes propios y divide por cada "
            "desviación típica, devolviendo una geometría circular donde lo normal y lo atípico se separan con claridad."
        ),
        pad_seconds=0.70,
    ),
]

LATEX_SPECS = {
    "mahal": (
        r"d_M(\mathbf{x},\boldsymbol{\mu}) = \sqrt{(\mathbf{x}-\boldsymbol{\mu})^{\top}\Sigma^{-1}(\mathbf{x}-\boldsymbol{\mu})}",
        ve.GOLD,
        3.1,
    ),
    "white": (
        r"\mathbf{x}_{\mathrm{white}} = \Lambda^{-1/2} R^{\top} (\mathbf{x} - \boldsymbol{\mu})",
        ve.CYAN,
        3.1,
    ),
    "pt_a": (r"\mathbf{x}_A", ve.GREEN, 3.0),
    "pt_b": (r"\mathbf{x}_B", ve.RED, 3.0),
}


def draw_plot(pd, pw, ph, sid, u, _t, fonts, tex):
    pc = ve.PlotCanvas(pd, pw, ph, fonts, scale=92.0)
    p = ve.ease_in_out(u) if sid == "s2_blanqueado" else 0.0

    # Smoothly un-rotate and whiten the space from tilted ellipse -> unit circle
    ang = math.pi / 4.0 * (1.0 - p)
    sx = ve.lerp(1.45, 1.0, p)
    sy = ve.lerp(0.32, 1.0, p)
    ca, sa = math.cos(ang), math.sin(ang)

    # Subtle background grid + linearly transformed basis grid
    pc.draw_grid(extent=5, color=ve.GRID_BASE, width=1)
    pc.draw_grid(
        extent=4,
        color=ve.rgba(ve.GRID_WARP, 115),
        matrix=((ca * sx, -sa * sy), (sa * sx, ca * sy)),
        width=1,
    )
    pc.draw_axes(xlabel="z1 (altura)", ylabel="z2 (envergadura)", ticks=(-3, -2, -1, 1, 2, 3))

    # Translucent ellipse fill + glowing contour
    pts = []
    for k in range(121):
        th = 2.0 * math.pi * k / 120
        e1, e2 = 2.0 * sx * math.cos(th), 2.0 * sy * math.sin(th)
        pts.append(pc.to_px(ca * e1 - sa * e2, sa * e1 + ca * e2))
    pd.polygon(pts, fill=ve.rgba(ve.GOLD, 32))
    pd.line(pts + [pts[0]], fill=ve.GOLD, width=3 * ve.AA)

    # Normal point A along major axis, anomalous point B off-axis
    ax_w = ca * (1.75 * sx)
    ay_w = sa * (1.75 * sx)
    bx_w = -sa * (1.65 * ve.lerp(0.55, 1.45, p))
    by_w = ca * (1.65 * ve.lerp(0.55, 1.45, p))

    ve.draw_dashed_line(pd, pc.cx, pc.cy, *pc.to_px(ax_w, ay_w), ve.rgba(ve.GREEN, 180), width=2 * ve.AA)
    ve.draw_dashed_line(pd, pc.cx, pc.cy, *pc.to_px(bx_w, by_w), ve.rgba(ve.RED, 180), width=2 * ve.AA)

    pc.draw_glow_point(ax_w, ay_w, ve.GREEN, r=7.0)
    pc.draw_glow_point(bx_w, by_w, ve.RED, r=7.0)
    pc.draw_latex(tex["pt_a"], ax_w, ay_w, offset_px=(34, -26), scale=1.15, pill_border=ve.GREEN)
    pc.draw_latex(tex["pt_b"], bx_w, by_w, offset_px=(-38, -26), scale=1.15, pill_border=ve.RED)


def draw_panel(frame, d, sid, u, _t, tex, fonts):
    pb = ve.PanelBuilder(frame, d, fonts, tex, scene_id=sid)
    if sid == "s1_correlacion":
        pb.heading("1. el problema de la correlación", color=ve.GOLD)
        pb.latex_box("mahal", border=ve.GOLD)
        pb.bullet("la nube está estirada a 45 grados por la correlación entre variables.", dot_color=ve.CYAN, opacity=ve.sub_progress(u, 0.05, 0.25))
        pb.bullet("el círculo euclídeo ignora la covarianza y confunde puntos normales con atípicos.", dot_color=ve.RED, opacity=ve.sub_progress(u, 0.30, 0.55))
        pb.callout(
            "intuición clave",
            "medir distancia sin conocer la forma de la nube distorsiona la anomalía real.",
            color=ve.RED,
            opacity=ve.sub_progress(u, 0.60, 0.82),
        )
    else:
        pb.heading("2. rotación + blanqueado", color=ve.CYAN)
        pb.latex_box("white", border=ve.CYAN)
        pb.bullet("R traspuesta alinea la elipse con los ejes principales.", dot_color=ve.VIOLET, opacity=ve.sub_progress(u, 0.08, 0.30))
        pb.bullet("Lambda a la menos un medio reescala cada eje a varianza unitaria.", dot_color=ve.CYAN, opacity=ve.sub_progress(u, 0.35, 0.60))
        pb.metric_box(
            [
                ("punto A (normal):  dentro de 2σ", ve.GREEN),
                ("punto B (atípico): lejos del radio", ve.RED),
            ],
            border=ve.GREEN,
            opacity=ve.sub_progress(u, 0.65, 0.88),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--qa-only", action="store_true", help="Render fast QA contact sheet only.")
    parser.add_argument("--out", type=Path, default=Path("/tmp/mahalanobis_demo.mp4"))
    parser.add_argument("--work-dir", type=Path, default=Path("/tmp/mahalanobis_demo_work"))
    args = parser.parse_args()

    ve.render_explainer_video(
        title="demo: distancia de mahalanobis",
        scenes=SCENES,
        latex_specs=LATEX_SPECS,
        draw_plot_fn=draw_plot,
        draw_panel_fn=draw_panel,
        output_mp4=args.out,
        work_dir=args.work_dir,
        qa_only=args.qa_only,
    )
