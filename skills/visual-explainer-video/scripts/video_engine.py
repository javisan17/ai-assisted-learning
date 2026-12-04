#!/usr/bin/env python3
r"""
Reusable 3Blue1Brown / Manim-inspired visual explainer video engine (v2).

Features:
- edge-tts neural Spanish narration with hash-based cache, lead-in silence & EBU R128 loudnorm
- TinyTeX pdflatex (\displaystyle by default) + pypdfium2 RGBA sprites with hash cache
- 2x supersampled RGBA Pillow plot canvas (supports halos, glows, translucent fills & plot LaTeX)
- High-level PlotCanvas & PanelBuilder UI helpers (word-wrap + automatic overflow detection)
- Smooth scene crossfades & intro/outro fades + embedded MP4 scene chapters
- Fast `qa_only=True` mode generating multi-point scene keyframes + contact sheet in seconds
- Compact animation-tuned H.264 (`crf 20 -tune animation`) + AAC 112k MP4 muxing
"""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import math
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple, Union

import edge_tts
import imageio_ffmpeg
import pypdfium2
from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.dont_write_bytecode = True

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
PDFLATEX = shutil.which("pdflatex") or str(Path.home() / ".local" / "bin" / "pdflatex")

# Standard 16:9 canvas & 2-zone layout
W, H = 1280, 720
FPS = 30
PLOT_X, PLOT_Y, PLOT_W, PLOT_H = 32, 74, 804, 608
PANEL_X0, PANEL_Y0, PANEL_X1, PANEL_Y1 = 858, 74, 1248, 682
PANEL_W = PANEL_X1 - PANEL_X0
PANEL_H = PANEL_Y1 - PANEL_Y0
PANEL_CX = (PANEL_X0 + PANEL_X1) // 2
AA = 2  # 2x supersampling factor for plot canvas

# 3Blue1Brown / Manim dark palette
BG = (11, 14, 20)
PANEL_BG = (17, 22, 33)
CARD_BG = (23, 30, 45)
PANEL_BORDER = (40, 52, 74)
GRID_BASE = (26, 35, 50)
GRID_WARP = (45, 96, 138)
AXIS_COL = (155, 168, 188)
CYAN = (88, 196, 221)
GREEN = (131, 193, 103)
RED = (252, 98, 85)
GOLD = (247, 208, 70)
VIOLET = (198, 120, 221)
ORANGE = (240, 155, 78)
WHITE = (242, 246, 252)
MUTED = (155, 166, 184)

Color = Union[Tuple[int, int, int], Tuple[int, int, int, int]]


@dataclass
class SceneSpec:
    id: str
    header_label: str
    narration: str
    pad_seconds: float = 0.60


def rgba(color: Color, alpha: int = 255) -> Tuple[int, int, int, int]:
    """Attach or override alpha (0..255) on an RGB/RGBA tuple."""
    return (int(color[0]), int(color[1]), int(color[2]), max(0, min(255, int(alpha))))


def _pick_font(candidates: Sequence[str]) -> str:
    for path in candidates:
        if Path(path).exists():
            return path
    raise FileNotFoundError(f"No suitable TTF font found among: {candidates}")


def load_fonts(aa: int = AA) -> Dict[str, ImageFont.FreeTypeFont]:
    reg = _pick_font([
        "/mnt/c/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ])
    bold = _pick_font([
        "/mnt/c/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ])
    mono = _pick_font([
        "/mnt/c/Windows/Fonts/consola.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ])
    return {
        "title": ImageFont.truetype(bold, 24),
        "sub": ImageFont.truetype(reg, 16),
        "card_h": ImageFont.truetype(bold, 20),
        "body": ImageFont.truetype(reg, 17),
        "body_b": ImageFont.truetype(bold, 17),
        "mono": ImageFont.truetype(mono, 16),
        "small": ImageFont.truetype(reg, 14),
        "ax": ImageFont.truetype(bold, 15 * aa),
        "tag": ImageFont.truetype(bold, 14 * aa),
    }


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def sub_progress(u: float, start: float, end: float, eased: bool = True) -> float:
    """Map scene progress u in [start, end] cleanly into [0, 1]."""
    if end <= start:
        return 1.0 if u >= start else 0.0
    p = clamp01((u - start) / (end - start))
    return ease_in_out(p) if eased else p


def blend_col(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = clamp01(t)
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _short_hash(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:14]


# ----------------------------------------------------------------------
# Audio synthesis (hash-cached edge-tts) & master track with loudnorm
# ----------------------------------------------------------------------


def get_audio_duration(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    if not m:
        raise RuntimeError(f"Could not read duration for {path}:\n{r.stderr}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


async def generate_all_tts(
    scenes: Sequence[SceneSpec],
    audio_dir: Path,
    voice: str = "es-ES-AlvaroNeural",
    rate: str = "-2%",
) -> Dict[str, Path]:
    audio_dir.mkdir(parents=True, exist_ok=True)

    async def synth_one(sc: SceneSpec):
        key = _short_hash(f"{voice}|{rate}|{sc.narration}")
        mp3 = audio_dir / f"{sc.id}_{key}.mp3"
        if not mp3.exists() or mp3.stat().st_size < 1024:
            comm = edge_tts.Communicate(text=sc.narration, voice=voice, rate=rate)
            await comm.save(str(mp3))
        return sc.id, mp3

    results = await asyncio.gather(*(synth_one(sc) for sc in scenes))
    return dict(results)


def build_audio_master(
    scenes: Sequence[SceneSpec],
    audio_map: Dict[str, Path],
    work_dir: Path,
    lead_in_seconds: float = 0.35,
    normalize_audio: bool = True,
) -> Tuple[List[dict], Path, float]:
    timeline = []
    cur = float(lead_in_seconds)
    inputs: List[str] = []
    filter_parts: List[str] = []
    concat_labels: List[str] = []

    # Prepend crisp lead-in silence so voice never starts clipped in Obsidian
    if lead_in_seconds > 0.01:
        filter_parts.append(
            f"anullsrc=r=48000:cl=stereo:d={lead_in_seconds:.3f}[alead]"
        )
        concat_labels.append("[alead]")

    for idx, sc in enumerate(scenes):
        mp3 = audio_map[sc.id]
        dur = get_audio_duration(mp3)
        total = dur + sc.pad_seconds
        timeline.append({
            "id": sc.id,
            "header_label": sc.header_label,
            "start": cur,
            "audio_dur": dur,
            "pad": sc.pad_seconds,
            "dur": total,
            "end": cur + total,
        })
        cur += total
        inputs.extend(["-i", str(mp3)])
        filter_parts.append(
            f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"apad=pad_dur={sc.pad_seconds:.3f},atrim=0:{total:.3f}[a{idx}]"
        )
        concat_labels.append(f"[a{idx}]")

    master_wav = work_dir / "master_audio.wav"
    concat_str = f"{''.join(concat_labels)}concat=n={len(concat_labels)}:v=0:a=1[aconcat]"
    if normalize_audio:
        post_str = "[aconcat]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[aout]"
    else:
        post_str = "[aconcat]aresample=48000[aout]"
    fc = ";".join(filter_parts + [concat_str, post_str])
    cmd = [FFMPEG, "-y"] + inputs + ["-filter_complex", fc, "-map", "[aout]", str(master_wav)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Audio concat failed:\n{r.stderr}")
    return timeline, master_wav, cur


def _write_chapters_metadata(title: str, timeline: Sequence[dict], meta_path: Path) -> Path:
    def esc(val: str) -> str:
        return val.replace("\\", "\\\\").replace("=", "\\=").replace(";", "\\;").replace("#", "\\#").replace("\n", " ")

    lines = [";FFMETADATA1", f"title={esc(title)}", ""]
    for idx, sc in enumerate(timeline):
        start_ms = 0 if idx == 0 else int(round(sc["start"] * 1000))
        end_ms = int(round(sc["end"] * 1000))
        lines.extend([
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={start_ms}",
            f"END={end_ms}",
            f"title={esc(sc['header_label'])}",
            "",
        ])
    meta_path.write_text("\n".join(lines), encoding="utf-8")
    return meta_path


# ----------------------------------------------------------------------
# Hash-cached LaTeX sprite rendering (\displaystyle by default)
# ----------------------------------------------------------------------


def render_latex_sprite(
    latex_body: str,
    color_rgb: Tuple[int, int, int] = WHITE,
    scale: float = 3.2,
    display_style: bool = True,
    cache_dir: Optional[Path] = None,
) -> Image.Image:
    """Compile a LaTeX math expression with pdflatex and return a tinted RGBA sprite."""
    cache_file: Optional[Path] = None
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        key = _short_hash(f"{display_style}|{scale:.3f}|{color_rgb}|{latex_body}")
        cache_file = cache_dir / f"tex_{key}.png"
        if cache_file.exists():
            return Image.open(cache_file).convert("RGBA")

    expr = f"\\displaystyle {latex_body}" if display_style else latex_body
    with tempfile.TemporaryDirectory() as td:
        tex_file = Path(td) / "eq.tex"
        tex_file.write_text(
            "\\documentclass[border=3pt]{standalone}\n"
            "\\usepackage{amsmath,amssymb}\n"
            "\\begin{document}\n"
            f"${expr}$\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        r = subprocess.run(
            [PDFLATEX, "-interaction=nonstopmode", "-output-directory", td, str(tex_file)],
            capture_output=True,
            text=True,
        )
        pdf_path = Path(td) / "eq.pdf"
        if r.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"pdflatex failed for {latex_body}:\n{r.stdout}\n{r.stderr}")
        doc = pypdfium2.PdfDocument(str(pdf_path))
        rgb = doc[0].render(scale=scale).to_pil().convert("L")
        doc.close()
        alpha = ImageChops.invert(rgb).point(lambda v: min(255, int(v * 1.15)))
        bbox = alpha.getbbox()
        if bbox:
            alpha = alpha.crop(bbox)
        out = Image.new("RGBA", alpha.size, color_rgb + (0,))
        out.putalpha(alpha)
        if cache_file is not None:
            out.save(cache_file, "PNG")
        return out


def build_latex_cache(
    specs: Dict[str, Tuple[str, Tuple[int, int, int], float]],
    cache_dir: Optional[Path] = None,
    display_style: bool = True,
) -> Dict[str, Image.Image]:
    return {
        k: render_latex_sprite(expr, col, scale=sc, display_style=display_style, cache_dir=cache_dir)
        for k, (expr, col, sc) in specs.items()
    }


# ----------------------------------------------------------------------
# Low-level drawing primitives (backwards-compatible + RGBA aware)
# ----------------------------------------------------------------------


def paste_alpha(dst: Image.Image, src: Image.Image, x: int, y: int, opacity: float = 1.0):
    if opacity <= 0.01:
        return
    img = src
    if opacity < 0.99:
        r, g, b, a = img.split()
        a = a.point(lambda v: int(v * opacity))
        img = Image.merge("RGBA", (r, g, b, a))
    dst.paste(img, (int(x), int(y)), img)


def paste_centered(
    dst: Image.Image,
    src: Image.Image,
    cx: int,
    y: int,
    max_w: int = 350,
    opacity: float = 1.0,
) -> int:
    """Paste sprite centered at cx, scaled to max_w if needed; returns pasted height."""
    if opacity <= 0.01:
        return 0
    img = src
    if img.width > max_w:
        nh = max(1, int(img.height * (max_w / img.width)))
        img = img.resize((max_w, nh), Image.Resampling.LANCZOS)
    paste_alpha(dst, img, cx - img.width // 2, y, opacity)
    return img.height


def paste_latex_plot(
    pd: ImageDraw.ImageDraw,
    sprite: Image.Image,
    cx: float,
    cy: float,
    *,
    max_w: Optional[int] = None,
    scale: float = 1.0,
    opacity: float = 1.0,
    pill_border: Optional[Color] = None,
    pill_fill: Optional[Color] = None,
    pill_pad_x: int = 16,
    pill_pad_y: int = 10,
):
    """Paste a LaTeX RGBA sprite directly onto the 2x supersampled plot canvas."""
    if opacity <= 0.01:
        return
    img = sprite
    if abs(scale - 1.0) > 1e-3:
        nw = max(1, int(round(img.width * scale)))
        nh = max(1, int(round(img.height * scale)))
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)
    if max_w is not None and img.width > max_w:
        nh = max(1, int(round(img.height * (max_w / img.width))))
        img = img.resize((max_w, nh), Image.Resampling.LANCZOS)

    x0 = int(round(cx - img.width / 2))
    y0 = int(round(cy - img.height / 2))
    if pill_fill is not None or pill_border is not None:
        fill_c = rgba(pill_fill or PANEL_BG, int(215 * opacity)) if pill_fill is not None else rgba(PANEL_BG, int(215 * opacity))
        border_c = rgba(pill_border, int(230 * opacity)) if pill_border is not None else rgba(PANEL_BORDER, int(200 * opacity))
        pd.rounded_rectangle(
            [x0 - pill_pad_x, y0 - pill_pad_y, x0 + img.width + pill_pad_x, y0 + img.height + pill_pad_y],
            radius=14,
            fill=fill_c,
            outline=border_c,
            width=3,
        )
    paste_alpha(pd._image, img, x0, y0, opacity=opacity)


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    color: Color,
    width: int = 4,
    head: int = 14,
):
    draw.line([(x0, y0), (x1, y1)], fill=color, width=width)
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 1e-3:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    p1 = (x1 - ux * head + px * (head * 0.45), y1 - uy * head + py * (head * 0.45))
    p2 = (x1 - ux * head - px * (head * 0.45), y1 - uy * head - py * (head * 0.45))
    draw.polygon([(x1, y1), p1, p2], fill=color)


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    color: Color,
    width: int = 3,
    dash: int = 14,
    gap: int = 10,
):
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 1:
        return
    ux, uy = dx / length, dy / length
    pos = 0.0
    while pos < length:
        end = min(length, pos + dash)
        draw.line([(x0 + ux * pos, y0 + uy * pos), (x0 + ux * end, y0 + uy * end)], fill=color, width=width)
        pos += dash + gap


def draw_polyline_dashed(
    draw: ImageDraw.ImageDraw,
    pts: Sequence[Tuple[float, float]],
    color: Color,
    width: int = 3,
    dash_every: int = 2,
):
    for i in range(0, len(pts) - 1, dash_every):
        draw.line([pts[i], pts[i + 1]], fill=color, width=width)


# ----------------------------------------------------------------------
# High-level UI Helpers: PlotCanvas & PanelBuilder
# ----------------------------------------------------------------------


class PlotCanvas:
    """Coordinate-aware 2x RGBA helper for the left 3Blue1Brown visual canvas."""

    def __init__(
        self,
        pd: ImageDraw.ImageDraw,
        pw: int,
        ph: int,
        fonts: Dict[str, ImageFont.FreeTypeFont],
        *,
        aa: int = AA,
        scale: float = 92.0,
        origin: Optional[Tuple[float, float]] = None,
    ) -> None:
        self.pd = pd
        self.img: Image.Image = pd._image
        self.pw = pw
        self.ph = ph
        self.fonts = fonts
        self.aa = aa
        self.scale = scale * aa
        self.cx = origin[0] if origin else pw / 2.0
        self.cy = origin[1] if origin else ph / 2.0

    def to_px(self, x: float, y: float) -> Tuple[float, float]:
        return (self.cx + x * self.scale, self.cy - y * self.scale)

    def draw_grid(
        self,
        *,
        extent: int = 6,
        color: Color = GRID_BASE,
        matrix: Optional[Tuple[Tuple[float, float], Tuple[float, float]]] = None,
        width: int = 1,
    ) -> None:
        """Draw fixed or linearly warped coordinate grid via 2x2 matrix ((a,b),(c,d))."""
        w = max(1, width * self.aa)
        m = matrix or ((1.0, 0.0), (0.0, 1.0))

        def xform(x: float, y: float) -> Tuple[float, float]:
            return self.to_px(m[0][0] * x + m[0][1] * y, m[1][0] * x + m[1][1] * y)

        for k in range(-extent, extent + 1):
            self.pd.line([xform(k, -extent), xform(k, extent)], fill=color, width=w)
            self.pd.line([xform(-extent, k), xform(extent, k)], fill=color, width=w)

    def draw_axes(
        self,
        *,
        xlabel: str = "",
        ylabel: str = "",
        color: Color = AXIS_COL,
        ticks: Optional[Sequence[int]] = None,
        pad: int = 24,
    ) -> None:
        p = pad * self.aa
        w = 2 * self.aa
        head = 10 * self.aa
        draw_arrow(self.pd, p, self.cy, self.pw - p, self.cy, color, width=w, head=head)
        draw_arrow(self.pd, self.cx, self.ph - p, self.cx, p, color, width=w, head=head)
        if ticks:
            tk = 5 * self.aa
            for v in ticks:
                if v == 0:
                    continue
                px, _ = self.to_px(v, 0)
                _, py = self.to_px(0, v)
                if p < px < self.pw - p:
                    self.pd.line([(px, self.cy - tk), (px, self.cy + tk)], fill=color, width=w)
                if p < py < self.ph - p:
                    self.pd.line([(self.cx - tk, py), (self.cx + tk, py)], fill=color, width=w)
        if xlabel:
            self.draw_pill_label(xlabel, self.pw - p - 12 * self.aa, self.cy + 26 * self.aa, color=color, align="right")
        if ylabel:
            self.draw_pill_label(ylabel, self.cx + 16 * self.aa, p + 12 * self.aa, color=color, align="left")

    def draw_glow_point(
        self,
        wx: float,
        wy: float,
        color: Tuple[int, int, int],
        *,
        r: float = 6.5,
        glow: bool = True,
        opacity: float = 1.0,
        ring: bool = True,
    ) -> Tuple[float, float]:
        """3Blue1Brown-style luminous point with soft translucent halo."""
        px, py = self.to_px(wx, wy)
        rr = r * self.aa
        if opacity <= 0.01:
            return (px, py)
        if glow:
            for mult, a in ((2.6, 36), (1.8, 72)):
                gr = rr * mult
                self.pd.ellipse(
                    [px - gr, py - gr, px + gr, py + gr],
                    fill=rgba(color, int(a * opacity)),
                )
        self.pd.ellipse(
            [px - rr, py - rr, px + rr, py + rr],
            fill=rgba(color, int(245 * opacity)),
            outline=rgba(WHITE, int(230 * opacity)) if ring else None,
            width=max(1, int(1.5 * self.aa)) if ring else 0,
        )
        return (px, py)

    def draw_pill_label(
        self,
        text: str,
        px: float,
        py: float,
        *,
        color: Tuple[int, int, int] = WHITE,
        border_color: Optional[Tuple[int, int, int]] = None,
        align: str = "center",
        font_key: str = "tag",
        opacity: float = 1.0,
    ) -> None:
        """Semi-transparent dark pill label that stays crisp even over curves or grids."""
        if opacity <= 0.01:
            return
        font = self.fonts[font_key]
        bbox = font.getbbox(text)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        pad_x, pad_y = 10 * self.aa, 5 * self.aa
        bw, bh = tw + 2 * pad_x, th + 2 * pad_y
        if align == "left":
            x0 = px
        elif align == "right":
            x0 = px - bw
        else:
            x0 = px - bw / 2.0
        y0 = py - bh / 2.0
        self.pd.rounded_rectangle(
            [x0, y0, x0 + bw, y0 + bh],
            radius=8 * self.aa,
            fill=rgba(BG, int(215 * opacity)),
            outline=rgba(border_color or color, int(190 * opacity)),
            width=max(1, int(1.5 * self.aa)),
        )
        self.pd.text((x0 + pad_x, y0 + pad_y - bbox[1]), text, fill=rgba(color, int(255 * opacity)), font=font)

    def draw_latex(
        self,
        sprite: Image.Image,
        wx: float,
        wy: float,
        *,
        offset_px: Tuple[float, float] = (0.0, 0.0),
        scale: float = 1.0,
        opacity: float = 1.0,
        pill_border: Optional[Color] = None,
    ) -> None:
        px, py = self.to_px(wx, wy)
        paste_latex_plot(
            self.pd,
            sprite,
            px + offset_px[0] * self.aa,
            py + offset_px[1] * self.aa,
            scale=scale,
            opacity=opacity,
            pill_border=pill_border,
            pill_fill=BG if pill_border is not None else None,
            pill_pad_x=10 * self.aa,
            pill_pad_y=6 * self.aa,
        )


class PanelBuilder:
    """Structured right-panel builder with automatic word-wrap & overflow detection."""

    _reported_overflows: set = set()

    def __init__(
        self,
        frame: Image.Image,
        d: ImageDraw.ImageDraw,
        fonts: Dict[str, ImageFont.FreeTypeFont],
        tex_cache: Dict[str, Image.Image],
        *,
        scene_id: str = "",
        pad_x: int = 24,
        pad_y: int = 22,
    ) -> None:
        self.frame = frame
        self.d = d
        self.fonts = fonts
        self.tex = tex_cache
        self.scene_id = scene_id
        self.x0 = PANEL_X0 + pad_x
        self.x1 = PANEL_X1 - pad_x
        self.max_w = self.x1 - self.x0
        self.y = PANEL_Y0 + pad_y
        self.overflowed = False

    def _check_overflow(self) -> None:
        if self.y > PANEL_Y1 - 12:
            self.overflowed = True
            key = self.scene_id or "panel"
            if key not in PanelBuilder._reported_overflows:
                PanelBuilder._reported_overflows.add(key)
                print(f"   [QA WARN] PanelBuilder overflow in '{key}': y={self.y} > {PANEL_Y1 - 12}")

    def _wrap_lines(self, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
        lines: List[str] = []
        for para in text.split("\n"):
            words = para.split()
            if not words:
                lines.append("")
                continue
            cur = words[0]
            for w in words[1:]:
                cand = f"{cur} {w}"
                if self.d.textlength(cand, font=font) <= max_w:
                    cur = cand
                else:
                    lines.append(cur)
                    cur = w
            lines.append(cur)
        return lines

    def _faded(self, col: Tuple[int, int, int], opacity: float) -> Tuple[int, int, int]:
        return blend_col(PANEL_BG, col, clamp01(opacity))

    def spacer(self, px: int = 12) -> None:
        self.y += px
        self._check_overflow()

    def heading(self, text: str, color: Tuple[int, int, int] = CYAN, divider: bool = True, opacity: float = 1.0) -> None:
        font = self.fonts["card_h"]
        col = self._faded(color, opacity)
        for line in self._wrap_lines(text, font, self.max_w):
            self.d.text((self.x0, self.y), line, fill=col, font=font)
            self.y += 28
        if divider:
            self.y += 4
            self.d.line([(self.x0, self.y), (self.x1, self.y)], fill=self._faded(PANEL_BORDER, opacity), width=1)
            self.y += 14
        else:
            self.y += 8
        self._check_overflow()

    def latex_box(
        self,
        key: str,
        *,
        border: Optional[Tuple[int, int, int]] = None,
        opacity: float = 1.0,
        pad_y: int = 14,
    ) -> None:
        if opacity <= 0.01:
            return
        sp = self.tex[key]
        inner_max = self.max_w - 24
        disp_h = sp.height if sp.width <= inner_max else max(1, int(sp.height * (inner_max / sp.width)))
        box_h = disp_h + 2 * pad_y
        self.d.rounded_rectangle(
            [self.x0, self.y, self.x1, self.y + box_h],
            radius=10,
            fill=self._faded(CARD_BG, opacity),
            outline=self._faded(border or PANEL_BORDER, opacity),
            width=1 if border is None else 2,
        )
        paste_centered(self.frame, sp, PANEL_CX, self.y + pad_y, max_w=inner_max, opacity=opacity)
        self.y += box_h + 14
        self._check_overflow()

    def text(
        self,
        content: str,
        *,
        color: Tuple[int, int, int] = WHITE,
        font_key: str = "body",
        opacity: float = 1.0,
        gap: int = 8,
    ) -> None:
        if opacity <= 0.01:
            return
        font = self.fonts[font_key]
        step = 24 if font_key in ("body", "body_b") else 20
        col = self._faded(color, opacity)
        for line in self._wrap_lines(content, font, self.max_w):
            self.d.text((self.x0, self.y), line, fill=col, font=font)
            self.y += step
        self.y += gap
        self._check_overflow()

    def bullet(
        self,
        content: str,
        *,
        dot_color: Tuple[int, int, int] = CYAN,
        text_color: Tuple[int, int, int] = WHITE,
        opacity: float = 1.0,
        gap: int = 10,
    ) -> None:
        if opacity <= 0.01:
            return
        font = self.fonts["body"]
        indent = 18
        lines = self._wrap_lines(content, font, self.max_w - indent)
        dc = self._faded(dot_color, opacity)
        tc = self._faded(text_color, opacity)
        self.d.ellipse([self.x0 + 1, self.y + 8, self.x0 + 9, self.y + 16], fill=dc)
        for line in lines:
            self.d.text((self.x0 + indent, self.y), line, fill=tc, font=font)
            self.y += 24
        self.y += gap
        self._check_overflow()

    def metric_box(
        self,
        rows: Sequence[Tuple[str, Tuple[int, int, int]]],
        *,
        border: Tuple[int, int, int] = GOLD,
        opacity: float = 1.0,
    ) -> None:
        if opacity <= 0.01:
            return
        font = self.fonts["mono"]
        pad_y = 12
        step = 24
        box_h = 2 * pad_y + len(rows) * step
        self.d.rounded_rectangle(
            [self.x0, self.y, self.x1, self.y + box_h],
            radius=10,
            fill=self._faded(BG, opacity),
            outline=self._faded(border, opacity),
            width=2,
        )
        cy = self.y + pad_y
        for line, col in rows:
            self.d.text((self.x0 + 14, cy), line, fill=self._faded(col, opacity), font=font)
            cy += step
        self.y += box_h + 14
        self._check_overflow()

    def callout(
        self,
        title: str,
        body: str,
        *,
        color: Tuple[int, int, int] = RED,
        opacity: float = 1.0,
    ) -> None:
        if opacity <= 0.01:
            return
        f_title = self.fonts["body_b"]
        f_body = self.fonts["small"]
        body_lines = self._wrap_lines(body, f_body, self.max_w - 28)
        pad_y = 12
        box_h = 2 * pad_y + 24 + len(body_lines) * 20
        bg_tint = blend_col(PANEL_BG, color, 0.14 * clamp01(opacity))
        self.d.rounded_rectangle(
            [self.x0, self.y, self.x1, self.y + box_h],
            radius=10,
            fill=bg_tint,
            outline=self._faded(color, opacity),
            width=2,
        )
        self.d.text((self.x0 + 14, self.y + pad_y), title, fill=self._faded(color, opacity), font=f_title)
        cy = self.y + pad_y + 26
        for line in body_lines:
            self.d.text((self.x0 + 14, cy), line, fill=self._faded(WHITE, opacity), font=f_body)
            cy += 20
        self.y += box_h + 12
        self._check_overflow()


# ----------------------------------------------------------------------
# Contact sheet generator & main rendering pipeline
# ----------------------------------------------------------------------


def _build_contact_sheet(
    frame_paths: Sequence[Tuple[str, Path]],
    out_path: Path,
    cols: int = 3,
    thumb_w: int = 420,
) -> Path:
    if not frame_paths:
        return out_path
    thumb_h = int(round(thumb_w * H / W))
    rows = math.ceil(len(frame_paths) / cols)
    pad = 14
    lbl_h = 24
    sheet_w = cols * thumb_w + (cols + 1) * pad
    sheet_h = rows * (thumb_h + lbl_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (8, 10, 15))
    sd = ImageDraw.Draw(sheet)
    font = load_fonts(aa=1)["small"]
    for idx, (label, path) in enumerate(frame_paths):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + pad)
        y = pad + r * (thumb_h + lbl_h + pad)
        sd.text((x + 4, y + 2), label, fill=CYAN, font=font)
        im = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y + lbl_h))
        sd.rectangle([x, y + lbl_h, x + thumb_w, y + lbl_h + thumb_h], outline=PANEL_BORDER, width=1)
    sheet.save(out_path, "PNG")
    return out_path


def render_explainer_video(
    title: str,
    scenes: Sequence[SceneSpec],
    latex_specs: Dict[str, Tuple[str, Tuple[int, int, int], float]],
    draw_plot_fn: Callable[[ImageDraw.ImageDraw, int, int, str, float, float, Dict[str, ImageFont.FreeTypeFont]], None],
    draw_panel_fn: Callable[[Image.Image, ImageDraw.ImageDraw, str, float, float, Dict[str, Image.Image], Dict[str, ImageFont.FreeTypeFont]], None],
    output_mp4: Path,
    work_dir: Path,
    voice: str = "es-ES-AlvaroNeural",
    rate: str = "-2%",
    fps: int = FPS,
    aa: int = AA,
    qa_fractions: Sequence[float] = (0.20, 0.58, 0.92),
    qa_fraction: Optional[float] = None,
    qa_only: bool = False,
    transition_seconds: float = 0.30,
    lead_in_seconds: float = 0.35,
    crf: int = 20,
    audio_bitrate: str = "112k",
    display_style: bool = True,
    workers: int = 4,
) -> Path:
    """
    Full pipeline:
      - If `qa_only=True`: compiles cached LaTeX + renders multi-point QA frames & contact sheet
        in seconds WITHOUT rendering the full MP4 (ideal for visual QA before final export).
      - If `qa_only=False`: hash-cached TTS -> loudnorm master audio -> cached LaTeX ->
        2x RGBA supersampled frames with smooth scene crossfades -> compact H.264/AAC MP4
        with embedded scene chapters + QA contact sheet.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    PanelBuilder._reported_overflows.clear()
    cache_dir = work_dir / "cache"
    qa_dir = work_dir / "qa_frames"
    qa_dir.mkdir(parents=True, exist_ok=True)

    fracs = (qa_fraction,) if qa_fraction is not None else tuple(qa_fractions)
    plot_takes_tex = len(inspect.signature(draw_plot_fn).parameters) >= 8

    print("1/4 Compiling LaTeX sprites via TinyTeX (hash-cached)...")
    tex_cache = build_latex_cache(latex_specs, cache_dir=cache_dir / "latex", display_style=display_style)
    fonts = load_fonts(aa=aa)

    pw, ph = PLOT_W * aa, PLOT_H * aa

    # Pre-render static background chrome once (copied per frame)
    base_chrome = Image.new("RGB", (W, H), BG)
    bd = ImageDraw.Draw(base_chrome)
    bd.text((34, 18), title, fill=WHITE, font=fonts["title"])
    bd.rounded_rectangle([PANEL_X0, PANEL_Y0, PANEL_X1, PANEL_Y1], radius=14, fill=PANEL_BG, outline=PANEL_BORDER, width=2)

    def render_scene_frame(sid: str, hdr_label: str, u: float, t: float, prog: float) -> Image.Image:
        # RGB canvas + "RGBA" draw mode enables true alpha blending in Pillow
        plot_img = Image.new("RGB", (pw, ph), BG)
        pd = ImageDraw.Draw(plot_img, "RGBA")
        if plot_takes_tex:
            draw_plot_fn(pd, pw, ph, sid, u, t, fonts, tex_cache)
        else:
            draw_plot_fn(pd, pw, ph, sid, u, t, fonts)
        plot_1x = plot_img.resize((PLOT_W, PLOT_H), Image.Resampling.LANCZOS)

        frame = base_chrome.copy()
        frame.paste(plot_1x, (PLOT_X, PLOT_Y))
        d = ImageDraw.Draw(frame)

        d.rounded_rectangle([PLOT_X, PLOT_Y, PLOT_X + PLOT_W, PLOT_Y + PLOT_H], radius=12, outline=PANEL_BORDER, width=2)
        tw = d.textlength(hdr_label, font=fonts["sub"])
        d.text((W - 34 - tw, 24), hdr_label, fill=CYAN, font=fonts["sub"])

        draw_panel_fn(frame, d, sid, u, t, tex_cache, fonts)

        d.rectangle([0, H - 6, W, H], fill=(24, 30, 44))
        d.rectangle([0, H - 6, int(W * clamp01(prog)), H], fill=CYAN)
        return frame

    # Fast QA-only mode (2-4 seconds total, zero full MP4 wait)
    if qa_only:
        print(f"2/2 [QA-ONLY] Rendering {len(scenes) * len(fracs)} keyframes across {len(scenes)} scenes...")
        saved_qa: List[Tuple[str, Path]] = []
        total_steps = max(1, len(scenes))
        for idx, sc in enumerate(scenes):
            for frac in fracs:
                prog = (idx + frac) / total_steps
                frame = render_scene_frame(sc.id, sc.header_label, frac, idx * 10.0 + frac * 10.0, prog)
                tag = f"{sc.id}_{int(round(frac * 100)):02d}"
                out_png = qa_dir / f"{tag}.png"
                frame.save(out_png, "PNG")
                saved_qa.append((f"{sc.id} @ {int(round(frac * 100))}%", out_png))
        sheet = _build_contact_sheet(saved_qa, qa_dir / "qa_contact_sheet.png", cols=min(3, max(1, len(fracs))))
        print(f"QA-only complete -> {sheet} ({len(saved_qa)} frames in {qa_dir})")
        return sheet

    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    print("2/4 Generating TTS narration via edge-tts (hash-cached) + loudnorm...")
    audio_map = asyncio.run(generate_all_tts(scenes, cache_dir / "audio", voice=voice, rate=rate))
    timeline, master_wav, total_dur = build_audio_master(
        scenes,
        audio_map,
        work_dir,
        lead_in_seconds=lead_in_seconds,
        normalize_audio=True,
    )
    for sc in timeline:
        print(f"   {sc['id']}: {sc['start']:.2f}s -> {sc['end']:.2f}s (audio {sc['audio_dur']:.2f}s + {sc['pad']:.2f}s)")

    chapters_file = _write_chapters_metadata(title, timeline, work_dir / "chapters.txt")

    total_frames = int(round(total_dur * fps))
    print(f"3/4 Rendering {total_frames} frames ({total_dur:.2f}s @ {fps}fps, crf={crf}, aac={audio_bitrate})...")

    # Map QA target frame indices
    qa_targets: Dict[int, Tuple[str, str]] = {}
    for sc in timeline:
        for frac in fracs:
            fidx = min(total_frames - 1, int(round((sc["start"] + sc["dur"] * frac) * fps)))
            tag = f"{sc['id']}_{int(round(frac * 100)):02d}"
            qa_targets[fidx] = (tag, f"{sc['id']} @ {int(round(frac * 100))}%")

    black_bg = Image.new("RGB", (W, H), BG)
    fade_out_s = min(0.35, timeline[-1]["pad"] * 0.7) if timeline else 0.0

    def render_timeline_frame(frame_idx: int) -> Tuple[int, Image.Image]:
        t = frame_idx / fps
        prog = frame_idx / max(1, total_frames - 1)

        # Locate active scene
        active_idx = len(timeline) - 1
        for idx, sc in enumerate(timeline):
            if t < sc["end"] or idx == len(timeline) - 1:
                active_idx = idx
                break
        sc = timeline[active_idx]
        u = clamp01((t - sc["start"]) / max(sc["dur"], 1e-6))
        frame = render_scene_frame(sc["id"], sc["header_label"], u, t, prog)

        # Intro fade-in during lead_in_seconds
        if lead_in_seconds > 0.01 and t < lead_in_seconds:
            frame = Image.blend(black_bg, frame, ease_out(t / lead_in_seconds))

        # Smooth crossfade from previous scene's end frame
        elif active_idx > 0 and transition_seconds > 0.01:
            dt = t - sc["start"]
            if 0.0 <= dt < transition_seconds:
                prev_sc = timeline[active_idx - 1]
                prev_frame = render_scene_frame(prev_sc["id"], prev_sc["header_label"], 1.0, prev_sc["end"], prog)
                frame = Image.blend(prev_frame, frame, ease_in_out(dt / transition_seconds))

        # Subtle outro fade
        if fade_out_s > 0.05 and (total_dur - t) < fade_out_s:
            rem = clamp01((total_dur - t) / fade_out_s)
            frame = Image.blend(black_bg, frame, ease_out(rem))

        return frame_idx, frame

    ff_cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
        "-i", "-",
        "-i", str(master_wav),
        "-i", str(chapters_file),
        "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "2",
        "-c:v", "libx264", "-preset", "medium", "-tune", "animation", "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", audio_bitrate,
        "-shortest", "-movflags", "+faststart",
        str(output_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    saved_qa: List[Tuple[str, Path]] = []
    batch_size = max(1, workers * 4)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for start_idx in range(0, total_frames, batch_size):
            end_idx = min(total_frames, start_idx + batch_size)
            for fidx, frame in pool.map(render_timeline_frame, range(start_idx, end_idx)):
                if fidx in qa_targets:
                    tag, lbl = qa_targets[fidx]
                    out_png = qa_dir / f"{tag}.png"
                    frame.save(out_png, "PNG")
                    saved_qa.append((lbl, out_png))
                assert proc.stdin is not None
                proc.stdin.write(frame.tobytes())

    assert proc.stdin is not None and proc.stderr is not None
    proc.stdin.close()
    stderr = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg encoding failed (rc={rc}):\n{stderr[-1500:]}")

    sheet = _build_contact_sheet(saved_qa, qa_dir / "qa_contact_sheet.png", cols=min(3, max(1, len(fracs))))
    size_mb = output_mp4.stat().st_size / (1024 * 1024)
    print(f"4/4 Saved: {output_mp4} ({size_mb:.2f} MB) | QA sheet: {sheet}")
    return output_mp4
