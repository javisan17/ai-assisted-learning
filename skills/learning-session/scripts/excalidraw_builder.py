#!/usr/bin/env python3
"""
Excalidraw visual whiteboard builder + Pillow 2x AA preview renderer for Obsidian.

Generates native, editable Obsidian Excalidraw v2 `.excalidraw.md` files using
high-level visual primitives (zones, panels, nodes, labeled curved arrows,
cartesian/2x2 axes, point clouds, rotated ellipses, polylines, annotations)
rather than text-heavy rectangle grids.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

from PIL import Image, ImageDraw, ImageFont

# Open Color palette tuned to light Excalidraw whiteboards (#ffffff)
PALETTE: Dict[str, Dict[str, str]] = {
    "ink": {
        "stroke": "#1e1e1e",
        "soft": "#f1f3f5",
        "zone": "#e9ecef",
        "dot": "#343a40",
        "text": "#1e1e1e",
    },
    "muted": {
        "stroke": "#868e96",
        "soft": "#f8f9fa",
        "zone": "#f1f3f5",
        "dot": "#adb5bd",
        "text": "#495057",
    },
    "blue": {
        "stroke": "#1971c2",
        "soft": "#e7f5ff",
        "zone": "#d0ebff",
        "dot": "#339af0",
        "text": "#1864ab",
    },
    "green": {
        "stroke": "#2f9e44",
        "soft": "#ebfbee",
        "zone": "#d3f9d8",
        "dot": "#40c057",
        "text": "#2b8a3e",
    },
    "red": {
        "stroke": "#e03131",
        "soft": "#fff5f5",
        "zone": "#ffe3e3",
        "dot": "#fa5252",
        "text": "#c92a2a",
    },
    "orange": {
        "stroke": "#e8590c",
        "soft": "#fff4e6",
        "zone": "#ffe8cc",
        "dot": "#fd7e14",
        "text": "#d9480f",
    },
    "violet": {
        "stroke": "#6741d9",
        "soft": "#f3f0ff",
        "zone": "#e5dbff",
        "dot": "#7950f2",
        "text": "#5f3dc4",
    },
    "teal": {
        "stroke": "#0c8599",
        "soft": "#e3fafc",
        "zone": "#c5f6fa",
        "dot": "#15aabf",
        "text": "#0b7285",
    },
    "yellow": {
        "stroke": "#d97706",
        "soft": "#fff9db",
        "zone": "#fff3bf",
        "dot": "#fab005",
        "text": "#b45309",
    },
}

# Excalidraw v2 font families: 5 = Excalifont (hand-drawn), 6 = Nunito, 3 = Cascadia/Mono
FONT_EXCALIFONT = 5
FONT_SANS = 6
FONT_MONO = 3

EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F02F]"
)


def _hex_to_rgba(color: str, opacity: int = 100) -> Tuple[int, int, int, int]:
    if not color or color == "transparent":
        return (0, 0, 0, 0)
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    a = int(round(max(0, min(100, opacity)) * 2.55))
    return (r, g, b, a)


def _resolve_color(color: str, role: str = "stroke") -> str:
    if color.startswith("#") or color == "transparent":
        return color
    entry = PALETTE.get(color, PALETTE["ink"])
    return entry.get(role, entry["stroke"])


def _find_font_path(font_family: int, bold: bool = False) -> Optional[str]:
    if font_family in (1, 5):  # Virgil / Excalifont
        candidates = [
            "/mnt/c/Windows/Fonts/segoeprb.ttf" if bold else "/mnt/c/Windows/Fonts/segoepr.ttf",
            "/mnt/c/Windows/Fonts/segoepr.ttf",
            "/mnt/c/Windows/Fonts/segoeuib.ttf" if bold else "/mnt/c/Windows/Fonts/segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    elif font_family == 3:  # Mono
        candidates = [
            "/mnt/c/Windows/Fonts/consolab.ttf" if bold else "/mnt/c/Windows/Fonts/consola.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ]
    else:  # Sans / Nunito / Helvetica
        candidates = [
            "/mnt/c/Windows/Fonts/segoeuib.ttf" if bold else "/mnt/c/Windows/Fonts/segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if bold
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return path
    return None


_FONT_CACHE: Dict[Tuple[int, int, bool], ImageFont.FreeTypeFont] = {}


def _get_font(font_family: int, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    key = (font_family, max(8, int(round(size))), bold)
    if key not in _FONT_CACHE:
        path = _find_font_path(font_family, bold=bold)
        if path:
            _FONT_CACHE[key] = ImageFont.truetype(path, key[1])
        else:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def measure_text(
    text: str,
    font_size: int = 16,
    font_family: int = FONT_EXCALIFONT,
    line_height: float = 1.25,
) -> Tuple[float, float]:
    """Estimate Excalidraw text box (width, height) conservatively so text never clips."""
    lines = text.split("\n") if text else [""]
    font = _get_font(font_family, font_size)
    # Conservative width factor avoids unexpected wrapping inside Obsidian Excalidraw.
    width_factor = 1.06 if font_family in (1, 5) else 1.04
    max_w = 0.0
    for line in lines:
        if not line:
            continue
        bbox = font.getbbox(line)
        w = (bbox[2] - bbox[0]) * width_factor
        if w > max_w:
            max_w = w
    total_h = max(1, len(lines)) * font_size * line_height
    return (round(max(max_w, font_size * 0.6), 1), round(total_h, 1))


def wrap_text(text: str, max_chars: int) -> str:
    """Word-wrap text gently preserving explicit newlines."""
    out_lines: List[str] = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            out_lines.append("")
            continue
        cur = words[0]
        for w in words[1:]:
            if len(cur) + 1 + len(w) <= max_chars:
                cur += " " + w
            else:
                out_lines.append(cur)
                cur = w
        out_lines.append(cur)
    return "\n".join(out_lines)


def _frac_index(n: int) -> str:
    """Monotonic Excalidraw-compatible fractional index string."""
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    base = len(digits)
    d2 = n % base
    d1 = (n // base) % base
    d0 = (n // (base * base)) % base
    return f"a{digits[d0]}{digits[d1]}{digits[d2]}"


@dataclass
class ElementRef:
    """Lightweight handle returned by Canvas methods for ergonomic linking."""

    id: str
    kind: str
    x: float
    y: float
    w: float
    h: float
    role: str = "node"  # 'node', 'zone', 'panel', 'point', 'note', 'decor'

    @property
    def cx(self) -> float:
        return self.x + self.w / 2.0

    @property
    def cy(self) -> float:
        return self.y + self.h / 2.0

    @property
    def left(self) -> float:
        return self.x

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def top(self) -> float:
        return self.y

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def anchor(self, side: str = "center", pad: float = 0.0) -> Tuple[float, float]:
        if side == "top":
            return (self.cx, self.y - pad)
        if side == "bottom":
            return (self.cx, self.y + self.h + pad)
        if side == "left":
            return (self.x - pad, self.cy)
        if side == "right":
            return (self.x + self.w + pad, self.cy)
        if side == "top-left":
            return (self.x + self.w * 0.25, self.y - pad)
        if side == "top-right":
            return (self.x + self.w * 0.75, self.y - pad)
        if side == "bottom-left":
            return (self.x + self.w * 0.25, self.y + self.h + pad)
        if side == "bottom-right":
            return (self.x + self.w * 0.75, self.y + self.h + pad)
        return (self.cx, self.cy)

    def fixed_point(self, side: str) -> List[float]:
        mapping = {
            "top": [0.5, 0.0],
            "bottom": [0.5, 1.0],
            "left": [0.0, 0.5],
            "right": [1.0, 0.5],
            "top-left": [0.25, 0.0],
            "top-right": [0.75, 0.0],
            "bottom-left": [0.25, 1.0],
            "bottom-right": [0.75, 1.0],
        }
        return mapping.get(side, [0.5, 0.5])


class Canvas:
    """Declarative Excalidraw v2 builder with auto-sizing, validation and PNG preview."""

    def __init__(
        self,
        bg_color: str = "#ffffff",
        grid_size: int = 20,
        default_font: int = FONT_EXCALIFONT,
        seed_base: int = 10000,
    ) -> None:
        self.bg_color = bg_color
        self.grid_size = grid_size
        self.default_font = default_font
        self._seed = seed_base
        self._counter = 0
        self._group_counter = 0
        self.elements: List[dict] = []
        self._by_id: Dict[str, dict] = {}
        self._refs: Dict[str, ElementRef] = {}
        self._node_word_counts: Dict[str, Tuple[int, int, str]] = {}
        self._arrow_labels: List[Tuple[str, str, float, float]] = []

    def _next_id(self, prefix: str = "el") -> str:
        self._counter += 1
        return f"{prefix}_{self._counter:03d}"

    def _next_group(self) -> str:
        self._group_counter += 1
        return f"grp_{self._group_counter:03d}"

    def _next_seed(self) -> int:
        self._seed += 137
        return self._seed

    def _base_element(
        self,
        el_id: str,
        el_type: str,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        stroke_color: str = "#1e1e1e",
        bg_color: str = "transparent",
        fill_style: str = "solid",
        stroke_width: float = 2,
        stroke_style: str = "solid",
        roughness: int = 1,
        opacity: int = 100,
        angle: float = 0.0,
        roundness: Optional[dict] = None,
        group_ids: Optional[List[str]] = None,
    ) -> dict:
        return {
            "id": el_id,
            "type": el_type,
            "x": round(float(x), 2),
            "y": round(float(y), 2),
            "width": round(float(w), 2),
            "height": round(float(h), 2),
            "angle": round(float(angle), 5),
            "strokeColor": stroke_color,
            "backgroundColor": bg_color,
            "fillStyle": fill_style,
            "strokeWidth": stroke_width,
            "strokeStyle": stroke_style,
            "roughness": roughness,
            "opacity": int(opacity),
            "groupIds": list(group_ids or []),
            "frameId": None,
            "index": _frac_index(len(self.elements)),
            "roundness": roundness,
            "seed": self._next_seed(),
            "version": 1,
            "versionNonce": self._next_seed(),
            "isDeleted": False,
            "boundElements": [],
            "updated": 1764672000000,
            "link": None,
            "locked": False,
        }

    def _add(self, el: dict) -> dict:
        self.elements.append(el)
        self._by_id[el["id"]] = el
        return el

    def _add_text_element(
        self,
        text: str,
        x: float,
        y: float,
        *,
        color: str = "ink",
        font_size: int = 16,
        font_family: Optional[int] = None,
        text_align: str = "left",
        vertical_align: str = "top",
        container_id: Optional[str] = None,
        group_ids: Optional[List[str]] = None,
        opacity: int = 100,
        width: Optional[float] = None,
        height: Optional[float] = None,
        el_id: Optional[str] = None,
    ) -> dict:
        ff = font_family if font_family is not None else self.default_font
        tw, th = measure_text(text, font_size=font_size, font_family=ff)
        w = width if width is not None else tw
        h = height if height is not None else th
        tid = el_id or self._next_id("txt")
        el = self._base_element(
            tid,
            "text",
            x,
            y,
            w,
            h,
            stroke_color=_resolve_color(color, "text"),
            bg_color="transparent",
            stroke_width=1,
            roughness=0,
            opacity=opacity,
            roundness=None,
            group_ids=group_ids,
        )
        el.update(
            {
                "text": text,
                "rawText": text,
                "originalText": text,
                "fontSize": int(font_size),
                "fontFamily": int(ff),
                "textAlign": text_align,
                "verticalAlign": vertical_align,
                "containerId": container_id,
                "autoResize": True,
                "lineHeight": 1.25,
            }
        )
        self._add(el)
        if container_id and container_id in self._by_id:
            self._by_id[container_id]["boundElements"].append({"id": tid, "type": "text"})
        return el

    # ------------------------------------------------------------------
    # High-level primitives
    # ------------------------------------------------------------------

    def title(
        self,
        text: str,
        x: float = 40,
        y: float = 24,
        *,
        subtitle: Optional[str] = None,
        color: str = "ink",
        font_size: int = 24,
        align: str = "left",
        underline_w: Optional[float] = None,
        accent: str = "blue",
    ) -> ElementRef:
        """Clean whiteboard header without heavy boxes."""
        tw, th = measure_text(text, font_size=font_size, font_family=self.default_font)
        tx = x - tw / 2 if align == "center" else x
        t_el = self._add_text_element(
            text,
            tx,
            y,
            color=color,
            font_size=font_size,
            text_align=align,
        )
        total_h = th
        if subtitle:
            sw, sh = measure_text(subtitle, font_size=14, font_family=FONT_SANS)
            sx = x - sw / 2 if align == "center" else x
            self._add_text_element(
                subtitle,
                sx,
                y + th + 4,
                color="muted",
                font_size=14,
                font_family=FONT_SANS,
                text_align=align,
            )
            total_h += 4 + sh
        if underline_w:
            ux = x - underline_w / 2 if align == "center" else x
            uy = y + total_h + 10
            self.polyline(
                [(ux, uy), (ux + underline_w, uy)],
                color=accent,
                stroke_width=2,
                opacity=55,
            )
            total_h += 14
        ref = ElementRef(t_el["id"], "text", tx, y, tw, total_h, role="note")
        self._refs[ref.id] = ref
        return ref

    def note(
        self,
        text: str,
        x: float,
        y: float,
        *,
        color: str = "ink",
        font_size: int = 15,
        align: str = "left",
        font_family: Optional[int] = None,
        opacity: int = 100,
    ) -> ElementRef:
        """Floating whiteboard annotation (no enclosing rectangle)."""
        ff = font_family if font_family is not None else self.default_font
        tw, th = measure_text(text, font_size=font_size, font_family=ff)
        tx = x - tw / 2 if align == "center" else (x - tw if align == "right" else x)
        el = self._add_text_element(
            text,
            tx,
            y,
            color=color,
            font_size=font_size,
            font_family=ff,
            text_align=align,
            opacity=opacity,
        )
        ref = ElementRef(el["id"], "text", tx, y, tw, th, role="note")
        self._refs[ref.id] = ref
        return ref

    def badge(
        self,
        text: str,
        cx: float,
        cy: float,
        *,
        color: str = "blue",
        font_size: int = 13,
    ) -> ElementRef:
        """Compact pill tag for concise callouts or regime labels."""
        tw, th = measure_text(text, font_size=font_size, font_family=FONT_SANS)
        w = max(56.0, tw + 24.0)
        h = max(26.0, th + 10.0)
        x, y = cx - w / 2.0, cy - h / 2.0
        rid = self._next_id("bdg")
        el = self._base_element(
            rid,
            "rectangle",
            x,
            y,
            w,
            h,
            stroke_color=_resolve_color(color, "stroke"),
            bg_color=_resolve_color(color, "soft"),
            fill_style="solid",
            stroke_width=1.5,
            roughness=0,
            roundness={"type": 3},
        )
        self._add(el)
        self._add_text_element(
            text,
            cx - tw / 2.0,
            cy - th / 2.0,
            color=color,
            font_size=font_size,
            font_family=FONT_SANS,
            text_align="center",
            vertical_align="middle",
            container_id=rid,
        )
        ref = ElementRef(rid, "rectangle", x, y, w, h, role="decor")
        self._refs[rid] = ref
        return ref

    def zone(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        label: Optional[str] = None,
        color: str = "blue",
        fill_style: str = "hachure",
        opacity: int = 30,
        dashed: bool = True,
        label_pos: str = "top-left",
    ) -> ElementRef:
        """Translucent semantic region for grouping ideas without heavy borders."""
        zid = self._next_id("zone")
        el = self._base_element(
            zid,
            "rectangle",
            x,
            y,
            w,
            h,
            stroke_color=_resolve_color(color, "stroke"),
            bg_color=_resolve_color(color, "zone"),
            fill_style=fill_style,
            stroke_width=1.5,
            stroke_style="dashed" if dashed else "solid",
            roughness=1,
            opacity=opacity,
            roundness={"type": 3},
        )
        self._add(el)
        if label:
            if label_pos == "top-center":
                lx, align = x + w / 2.0, "center"
            elif label_pos in ("top-right", "bottom-right"):
                lx, align = x + w - 14, "right"
            else:
                lx, align = x + 14, "left"
            ly = (y + h - 26) if label_pos.startswith("bottom") else (y + 10)
            self.note(
                label,
                lx,
                ly,
                color=color,
                font_size=14,
                align=align,
                font_family=FONT_SANS,
            )
        ref = ElementRef(zid, "rectangle", x, y, w, h, role="zone")
        self._refs[zid] = ref
        return ref

    def panel(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        title: Optional[str] = None,
        subtitle: Optional[str] = None,
        color: str = "blue",
        border_color: str = "#dee2e6",
        bg_color: str = "#fcfcfd",
    ) -> ElementRef:
        """Clean whiteboard panel for side-by-side explanatory slides."""
        pid = self._next_id("pnl")
        el = self._base_element(
            pid,
            "rectangle",
            x,
            y,
            w,
            h,
            stroke_color=border_color,
            bg_color=bg_color,
            fill_style="solid",
            stroke_width=1.5,
            roughness=0,
            opacity=100,
            roundness={"type": 3},
        )
        self._add(el)
        if title:
            self.polyline(
                [(x + 16, y + 14), (x + 16, y + (44 if subtitle else 34))],
                color=color,
                stroke_width=4,
                roughness=0,
            )
            self.note(
                title,
                x + 28,
                y + 12,
                color=color,
                font_size=18,
                font_family=self.default_font,
            )
            if subtitle:
                self.note(
                    subtitle,
                    x + 28,
                    y + 36,
                    color="muted",
                    font_size=13,
                    font_family=FONT_SANS,
                )
        ref = ElementRef(pid, "rectangle", x, y, w, h, role="panel")
        self._refs[pid] = ref
        return ref

    def node(
        self,
        text: str,
        cx: float,
        cy: float,
        *,
        subtitle: Optional[str] = None,
        shape: str = "rectangle",
        color: str = "blue",
        fill: str = "soft",  # 'soft', 'transparent', 'hachure', or hex
        w: Optional[float] = None,
        h: Optional[float] = None,
        font_size: int = 17,
        subtitle_size: int = 13,
        stroke_width: float = 2,
        dashed: bool = False,
        roughness: int = 1,
    ) -> ElementRef:
        """Concise concept node (rectangle, ellipse, diamond) with auto-sizing."""
        tw, th = measure_text(text, font_size=font_size, font_family=self.default_font)
        sw, sh = (
            measure_text(subtitle, font_size=subtitle_size, font_family=FONT_SANS)
            if subtitle
            else (0.0, 0.0)
        )
        content_w = max(tw, sw)
        gap = 5.0 if subtitle else 0.0
        content_h = th + gap + sh

        if shape == "diamond":
            pad_x, pad_y = max(46.0, content_w * 0.45), max(34.0, content_h * 0.65)
            roundness = {"type": 2}
        elif shape == "ellipse":
            pad_x, pad_y = max(36.0, content_w * 0.25), max(24.0, content_h * 0.35)
            roundness = {"type": 2}
        else:
            shape = "rectangle"
            pad_x, pad_y = 32.0, 22.0
            roundness = {"type": 3}

        bw = max(w or 0.0, content_w + pad_x)
        bh = max(h or 0.0, content_h + pad_y)
        x, y = cx - bw / 2.0, cy - bh / 2.0

        fill_style = "hachure" if fill == "hachure" else "solid"
        if fill == "transparent":
            bg = "transparent"
        elif fill in ("soft", "hachure"):
            bg = _resolve_color(color, "soft")
        else:
            bg = fill

        nid = self._next_id("nod")
        grp = [self._next_group()] if subtitle else []

        el = self._base_element(
            nid,
            shape,
            x,
            y,
            bw,
            bh,
            stroke_color=_resolve_color(color, "stroke"),
            bg_color=bg,
            fill_style=fill_style,
            stroke_width=stroke_width,
            stroke_style="dashed" if dashed else "solid",
            roughness=roughness,
            roundness=roundness,
            group_ids=grp,
        )
        self._add(el)

        if subtitle:
            top_y = cy - content_h / 2.0
            self._add_text_element(
                text,
                cx - tw / 2.0,
                top_y,
                color=color if fill == "transparent" else "ink",
                font_size=font_size,
                font_family=self.default_font,
                text_align="center",
                vertical_align="top",
                group_ids=grp,
            )
            self._add_text_element(
                subtitle,
                cx - sw / 2.0,
                top_y + th + gap,
                color="muted",
                font_size=subtitle_size,
                font_family=FONT_SANS,
                text_align="center",
                vertical_align="top",
                group_ids=grp,
            )
        else:
            self._add_text_element(
                text,
                cx - tw / 2.0,
                cy - th / 2.0,
                color=color if fill == "transparent" else "ink",
                font_size=font_size,
                font_family=self.default_font,
                text_align="center",
                vertical_align="middle",
                container_id=nid,
            )

        full_text = f"{text} {subtitle or ''}".strip()
        word_count = len(full_text.split())
        line_count = len(text.split("\n")) + (len(subtitle.split("\n")) if subtitle else 0)
        self._node_word_counts[nid] = (word_count, line_count, text.replace("\n", " "))

        ref = ElementRef(nid, shape, x, y, bw, bh, role="node")
        self._refs[nid] = ref
        return ref

    def _pick_sides(
        self, src: ElementRef, dst: ElementRef, src_side: str, dst_side: str
    ) -> Tuple[str, str]:
        dx = dst.cx - src.cx
        dy = dst.cy - src.cy
        if src_side == "auto":
            if abs(dx) >= abs(dy) * 0.85:
                src_side = "right" if dx >= 0 else "left"
            else:
                src_side = "bottom" if dy >= 0 else "top"
        if dst_side == "auto":
            if abs(dx) >= abs(dy) * 0.85:
                dst_side = "left" if dx >= 0 else "right"
            else:
                dst_side = "top" if dy >= 0 else "bottom"
        return src_side, dst_side

    def arrow(
        self,
        src: Union[ElementRef, Tuple[float, float]],
        dst: Union[ElementRef, Tuple[float, float]],
        *,
        label: Optional[str] = None,
        color: str = "ink",
        dashed: bool = False,
        bidirectional: bool = False,
        curve: float = 0.0,
        src_side: str = "auto",
        dst_side: str = "auto",
        gap: float = 6.0,
        stroke_width: float = 2,
        font_size: int = 13,
        label_offset: Tuple[float, float] = (0.0, 0.0),
        end_head: Optional[str] = "arrow",
        start_head: Optional[str] = None,
    ) -> ElementRef:
        """Straight or curved arrow with optional binding and centered relationship label."""
        if isinstance(src, ElementRef) and isinstance(dst, ElementRef):
            s_side, d_side = self._pick_sides(src, dst, src_side, dst_side)
            x1, y1 = src.anchor(s_side, pad=gap)
            x2, y2 = dst.anchor(d_side, pad=gap)
        elif isinstance(src, ElementRef):
            s_side = src_side if src_side != "auto" else "right"
            x1, y1 = src.anchor(s_side, pad=gap)
            x2, y2 = dst
            d_side = "center"
        elif isinstance(dst, ElementRef):
            x1, y1 = src
            d_side = dst_side if dst_side != "auto" else "left"
            x2, y2 = dst.anchor(d_side, pad=gap)
            s_side = "center"
        else:
            x1, y1 = src
            x2, y2 = dst
            s_side, d_side = "center", "center"

        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy) or 1.0
        if abs(curve) > 1e-3:
            nx, ny = -dy / dist, dx / dist
            mx = dx / 2.0 + nx * curve
            my = dy / 2.0 + ny * curve
            pts = [[0.0, 0.0], [round(mx, 2), round(my, 2)], [round(dx, 2), round(dy, 2)]]
            roundness = {"type": 2}
            mid_x = x1 + 0.5 * mx + 0.25 * dx
            mid_y = y1 + 0.5 * my + 0.25 * dy
        else:
            pts = [[0.0, 0.0], [round(dx, 2), round(dy, 2)]]
            roundness = None
            mid_x = x1 + dx / 2.0
            mid_y = y1 + dy / 2.0

        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        bw = max(xs) - min(xs)
        bh = max(ys) - min(ys)

        aid = self._next_id("arr")
        el = self._base_element(
            aid,
            "arrow",
            x1,
            y1,
            bw,
            bh,
            stroke_color=_resolve_color(color, "stroke"),
            bg_color="transparent",
            stroke_width=stroke_width,
            stroke_style="dashed" if dashed else "solid",
            roughness=1,
            roundness=roundness,
        )
        el["points"] = pts
        el["startArrowhead"] = "arrow" if bidirectional else start_head
        el["endArrowhead"] = end_head
        el["elbowed"] = False

        if isinstance(src, ElementRef) and src.id in self._by_id and src.role != "note":
            el["startBinding"] = {
                "elementId": src.id,
                "focus": 0,
                "gap": gap,
                "fixedPoint": src.fixed_point(s_side),
            }
            self._by_id[src.id]["boundElements"].append({"id": aid, "type": "arrow"})
        else:
            el["startBinding"] = None

        if isinstance(dst, ElementRef) and dst.id in self._by_id and dst.role != "note":
            el["endBinding"] = {
                "elementId": dst.id,
                "focus": 0,
                "gap": gap,
                "fixedPoint": dst.fixed_point(d_side),
            }
            self._by_id[dst.id]["boundElements"].append({"id": aid, "type": "arrow"})
        else:
            el["endBinding"] = None

        self._add(el)

        if label:
            tw, th = measure_text(label, font_size=font_size, font_family=FONT_SANS)
            lx = mid_x + label_offset[0] - tw / 2.0
            ly = mid_y + label_offset[1] - th / 2.0
            use_bound = label_offset == (0.0, 0.0)
            self._add_text_element(
                label,
                lx,
                ly,
                color=color,
                font_size=font_size,
                font_family=FONT_SANS,
                text_align="center",
                vertical_align="middle",
                container_id=aid if use_bound else None,
            )
            # Project label box onto arrow direction so vertical arrows aren't falsely flagged
            ux, uy = abs(dx) / dist, abs(dy) / dist
            projected_span = ux * tw + uy * th
            self._arrow_labels.append((aid, label, dist, projected_span))

        ref = ElementRef(
            aid, "arrow", x1 + min(xs), y1 + min(ys), bw, bh, role="decor"
        )
        self._refs[aid] = ref
        return ref

    def polyline(
        self,
        points: Sequence[Tuple[float, float]],
        *,
        color: str = "ink",
        stroke_width: float = 2,
        dashed: bool = False,
        curved: bool = False,
        closed: bool = False,
        fill: str = "none",
        fill_style: str = "solid",
        opacity: int = 100,
        roughness: int = 1,
    ) -> ElementRef:
        """Multi-point line/curve for boundaries, dendrogram branches, separators, polygons."""
        pts_list = list(points)
        if closed and pts_list[0] != pts_list[-1]:
            pts_list.append(pts_list[0])
        x0, y0 = pts_list[0]
        rel = [[round(px - x0, 2), round(py - y0, 2)] for px, py in pts_list]
        xs = [p[0] for p in rel]
        ys = [p[1] for p in rel]
        bw = max(xs) - min(xs)
        bh = max(ys) - min(ys)

        bg = "transparent" if fill in ("none", "transparent") else _resolve_color(fill, "soft")
        lid = self._next_id("lin")
        el = self._base_element(
            lid,
            "line",
            x0,
            y0,
            bw,
            bh,
            stroke_color=_resolve_color(color, "stroke"),
            bg_color=bg,
            fill_style=fill_style,
            stroke_width=stroke_width,
            stroke_style="dashed" if dashed else "solid",
            roughness=roughness,
            opacity=opacity,
            roundness={"type": 2} if curved else None,
        )
        el["points"] = rel
        el["startArrowhead"] = None
        el["endArrowhead"] = None
        el["startBinding"] = None
        el["endBinding"] = None
        self._add(el)

        ref = ElementRef(lid, "line", x0 + min(xs), y0 + min(ys), bw, bh, role="decor")
        self._refs[lid] = ref
        return ref

    def axes(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        xlabel: str = "",
        ylabel: str = "",
        color: str = "muted",
        quadrant: bool = False,
        poles: Optional[Dict[str, str]] = None,
    ) -> ElementRef:
        """Cartesian L-axes or centered 2x2 trade-off quadrant axes."""
        if quadrant:
            cx, cy = x + w / 2.0, y + h / 2.0
            self.arrow((x, cy), (x + w, cy), color=color, bidirectional=True, stroke_width=1.5)
            self.arrow((cx, y + h), (cx, y), color=color, bidirectional=True, stroke_width=1.5)
            if poles:
                if "top" in poles:
                    self.note(poles["top"], cx, y - 24, color="ink", font_size=14, align="center", font_family=FONT_SANS)
                if "bottom" in poles:
                    self.note(poles["bottom"], cx, y + h + 8, color="ink", font_size=14, align="center", font_family=FONT_SANS)
                if "left" in poles:
                    self.note(poles["left"], x - 10, cy - 10, color="ink", font_size=14, align="right", font_family=FONT_SANS)
                if "right" in poles:
                    self.note(poles["right"], x + w + 10, cy - 10, color="ink", font_size=14, align="left", font_family=FONT_SANS)
        else:
            self.arrow((x, y + h), (x + w, y + h), color=color, stroke_width=1.5)
            self.arrow((x, y + h), (x, y), color=color, stroke_width=1.5)
            if xlabel:
                self.note(xlabel, x + w, y + h + 8, color="muted", font_size=13, align="right", font_family=FONT_SANS)
            if ylabel:
                self.note(ylabel, x - 6, y - 24, color="muted", font_size=13, align="left", font_family=FONT_SANS)
        return ElementRef(f"axes_{self._counter}", "group", x, y, w, h, role="decor")

    def point(
        self,
        cx: float,
        cy: float,
        *,
        r: float = 6.5,
        color: str = "blue",
        hollow: bool = False,
        label: Optional[str] = None,
        label_offset: Tuple[float, float] = (0.0, -22.0),
        stroke_width: float = 1.5,
    ) -> ElementRef:
        """Small circular data point (scatter plots, clusters, nodes, centroids)."""
        pid = self._next_id("pt")
        stroke = _resolve_color(color, "stroke")
        bg = "#ffffff" if hollow else _resolve_color(color, "dot")
        el = self._base_element(
            pid,
            "ellipse",
            cx - r,
            cy - r,
            2 * r,
            2 * r,
            stroke_color=stroke,
            bg_color=bg,
            fill_style="solid",
            stroke_width=stroke_width,
            roughness=0,
            roundness={"type": 2},
        )
        self._add(el)
        if label:
            self.note(
                label,
                cx + label_offset[0],
                cy + label_offset[1],
                color=color,
                font_size=13,
                align="center",
                font_family=FONT_SANS,
            )
        ref = ElementRef(pid, "ellipse", cx - r, cy - r, 2 * r, 2 * r, role="point")
        self._refs[pid] = ref
        return ref

    def ellipse_contour(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        *,
        angle_deg: float = 0.0,
        color: str = "blue",
        dashed: bool = True,
        fill: str = "zone",  # 'none', 'zone', 'soft'
        fill_style: str = "hachure",
        opacity: int = 35,
        stroke_width: float = 1.5,
    ) -> ElementRef:
        """Rotated ellipse for Gaussian contours, Mahalanobis regions, cluster halos, Venn sets."""
        eid = self._next_id("elp")
        bg = "transparent" if fill in ("none", "transparent") else _resolve_color(color, fill)
        el = self._base_element(
            eid,
            "ellipse",
            cx - rx,
            cy - ry,
            2 * rx,
            2 * ry,
            stroke_color=_resolve_color(color, "stroke"),
            bg_color=bg,
            fill_style=fill_style,
            stroke_width=stroke_width,
            stroke_style="dashed" if dashed else "solid",
            roughness=1,
            opacity=opacity,
            angle=math.radians(angle_deg),
            roundness={"type": 2},
        )
        self._add(el)
        ref = ElementRef(eid, "ellipse", cx - rx, cy - ry, 2 * rx, 2 * ry, role="zone")
        self._refs[eid] = ref
        return ref

    def point_cloud(
        self,
        points: Sequence[Tuple[float, float]],
        *,
        color: str = "blue",
        r: float = 6.0,
        halo: bool = True,
        halo_pad: float = 18.0,
        halo_dashed: bool = True,
        label: Optional[str] = None,
        label_pos: str = "top",
    ) -> List[ElementRef]:
        """Draws a data cluster (translucent enclosing halo + crisp data dots)."""
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        cx = (min(xs) + max(xs)) / 2.0
        cy = (min(ys) + max(ys)) / 2.0
        rx = (max(xs) - min(xs)) / 2.0 + halo_pad
        ry = (max(ys) - min(ys)) / 2.0 + halo_pad
        if halo:
            self.ellipse_contour(
                cx, cy, rx, ry, color=color, dashed=halo_dashed, fill="zone", fill_style="hachure", opacity=32
            )
        refs = [self.point(px, py, r=r, color=color) for px, py in points]
        if label:
            ly = (cy - ry - 20) if label_pos == "top" else (cy + ry + 6)
            self.note(label, cx, ly, color=color, font_size=14, align="center", font_family=FONT_SANS)
        return refs

    # ------------------------------------------------------------------
    # Validation & serialization
    # ------------------------------------------------------------------

    def validate(self, max_words_per_node: int = 16, max_lines_per_node: int = 4) -> List[str]:
        """Return list of structural or visual-density warnings (empty = clean)."""
        warnings: List[str] = []
        ids = [e["id"] for e in self.elements]
        if len(ids) != len(set(ids)):
            warnings.append("Duplicate element IDs detected.")

        for el in self.elements:
            if el["type"] == "text":
                txt = el.get("text", "")
                if EMOJI_RE.search(txt):
                    warnings.append(f"Emoji detected in text element {el['id']}: {txt!r}")
                cid = el.get("containerId")
                if cid:
                    parent = self._by_id.get(cid)
                    if not parent:
                        warnings.append(f"Text {el['id']} references missing container {cid}")
                    elif not any(b["id"] == el["id"] for b in parent.get("boundElements", [])):
                        warnings.append(f"Container {cid} missing boundElement for text {el['id']}")

        for nid, (wc, lc, snippet) in self._node_word_counts.items():
            if wc > max_words_per_node or lc > max_lines_per_node:
                warnings.append(
                    f"Node {nid} ({snippet!r}) is text-heavy ({wc} words, {lc} lines; "
                    f"recommended <= {max_words_per_node} words, <= {max_lines_per_node} lines)."
                )

        for aid, lbl, dist, proj_span in self._arrow_labels:
            if dist < proj_span + 22:
                warnings.append(
                    f"Arrow {aid} (len={dist:.0f}px) is tight for label {lbl!r} "
                    f"(projected={proj_span:.0f}px); widen spacing."
                )

        node_refs = [r for r in self._refs.values() if r.role == "node"]
        for i in range(len(node_refs)):
            a = node_refs[i]
            for j in range(i + 1, len(node_refs)):
                b = node_refs[j]
                if (
                    a.x < b.right - 2
                    and a.right > b.x + 2
                    and a.y < b.bottom - 2
                    and a.bottom > b.y + 2
                ):
                    warnings.append(f"Nodes {a.id} and {b.id} overlap visually.")

        return warnings

    def to_excalidraw_dict(self) -> dict:
        return {
            "type": "excalidraw",
            "version": 2,
            "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
            "elements": self.elements,
            "appState": {
                "theme": "light",
                "gridSize": self.grid_size,
                "viewBackgroundColor": self.bg_color,
            },
            "files": {},
        }

    def to_markdown(self) -> str:
        text_blocks: List[str] = []
        for el in self.elements:
            if el["type"] == "text" and not el.get("isDeleted"):
                raw = el.get("originalText", el.get("text", "")).strip()
                if raw:
                    text_blocks.append(f"{raw} ^{el['id']}")

        text_section = "\n\n".join(text_blocks)
        payload = json.dumps(self.to_excalidraw_dict(), indent=2, ensure_ascii=False)
        return (
            "---\n\n"
            "excalidraw-plugin: parsed\n"
            "tags: [excalidraw]\n\n"
            "---\n"
            "==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠== "
            "You can decompress Drawing data with the command palette: 'Decompress current Excalidraw file'. "
            "For more info check in plugin settings under 'Saving'\n\n"
            "# Excalidraw Data\n\n"
            "## Text Elements\n"
            f"{text_section}\n\n"
            "%%\n"
            "## Drawing\n"
            "```json\n"
            f"{payload}\n"
            "```\n"
            "%%\n"
        )

    def save(self, md_path: Union[str, Path]) -> Path:
        p = Path(md_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.to_markdown(), encoding="utf-8")
        return p

    def render_preview(self, png_path: Union[str, Path], padding: int = 44, scale: int = 2) -> Path:
        return render_excalidraw_dict(self.to_excalidraw_dict(), png_path, padding=padding, scale=scale)


# ----------------------------------------------------------------------
# Standalone 2x anti-aliased Pillow preview renderer (also reads existing .excalidraw.md)
# ----------------------------------------------------------------------


def _sample_quadratic(p0, p1, p2, steps: int = 28) -> List[Tuple[float, float]]:
    out = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        out.append((x, y))
    return out


def _draw_dashed_polyline(
    draw: ImageDraw.ImageDraw,
    pts: Sequence[Tuple[float, float]],
    color: Tuple[int, int, int, int],
    width: int,
    dash: float = 12.0,
    gap: float = 8.0,
) -> None:
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        seg_len = math.hypot(x2 - x1, y2 - y1)
        if seg_len < 1e-3:
            continue
        ux, uy = (x2 - x1) / seg_len, (y2 - y1) / seg_len
        d = 0.0
        while d < seg_len:
            end = min(d + dash, seg_len)
            draw.line(
                [(x1 + ux * d, y1 + uy * d), (x1 + ux * end, y1 + uy * end)],
                fill=color,
                width=width,
            )
            d += dash + gap


def _draw_arrowhead(
    draw: ImageDraw.ImageDraw,
    tip: Tuple[float, float],
    prev: Tuple[float, float],
    color: Tuple[int, int, int, int],
    width: int,
    size: float,
) -> None:
    ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
    spread = math.radians(26)
    p1 = (tip[0] - size * math.cos(ang - spread), tip[1] - size * math.sin(ang - spread))
    p2 = (tip[0] - size * math.cos(ang + spread), tip[1] - size * math.sin(ang + spread))
    draw.line([p1, tip, p2], fill=color, width=width, joint="curve")


def _draw_hachure(
    layer: Image.Image,
    mask: Image.Image,
    bbox: Tuple[int, int, int, int],
    color: Tuple[int, int, int, int],
    spacing: int,
    stroke_w: int,
    cross: bool = False,
) -> None:
    x0, y0, x1, y1 = bbox
    h_img = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(h_img)
    h = y1 - y0
    for sx in range(x0 - h, x1 + h, spacing):
        hd.line([(sx, y1), (sx + h, y0)], fill=color, width=stroke_w)
        if cross:
            hd.line([(sx, y0), (sx + h, y1)], fill=color, width=stroke_w)
    layer.paste(h_img, (0, 0), mask)


def _element_bounds(el: dict) -> Tuple[float, float, float, float]:
    t = el["type"]
    x, y = float(el["x"]), float(el["y"])
    if t in ("line", "arrow") and el.get("points"):
        xs = [x + p[0] for p in el["points"]]
        ys = [y + p[1] for p in el["points"]]
        return (min(xs), min(ys), max(xs), max(ys))
    return (x, y, x + float(el.get("width", 0)), y + float(el.get("height", 0)))


def render_excalidraw_dict(
    data: dict,
    png_path: Union[str, Path],
    padding: int = 44,
    scale: int = 2,
) -> Path:
    """Render an Excalidraw v2 dict to a crisp 2x anti-aliased PNG preview."""
    elements = [e for e in data.get("elements", []) if not e.get("isDeleted")]
    if not elements:
        raise ValueError("Cannot render empty Excalidraw scene.")

    by_id = {e["id"]: e for e in elements}

    min_x = min(_element_bounds(e)[0] for e in elements)
    min_y = min(_element_bounds(e)[1] for e in elements)
    max_x = max(_element_bounds(e)[2] for e in elements)
    max_y = max(_element_bounds(e)[3] for e in elements)

    w_px = int(math.ceil((max_x - min_x + 2 * padding)))
    h_px = int(math.ceil((max_y - min_y + 2 * padding)))

    S = max(1, int(scale))
    bg_hex = data.get("appState", {}).get("viewBackgroundColor", "#ffffff")
    base = Image.new("RGBA", (w_px * S, h_px * S), _hex_to_rgba(bg_hex, 100))

    def tx(v: float) -> float:
        return (v - min_x + padding) * S

    def ty(v: float) -> float:
        return (v - min_y + padding) * S

    grid_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid_layer)
    step = 40 * S
    for gx in range(step, base.width, step):
        for gy in range(step, base.height, step):
            gd.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=(222, 226, 230, 95))
    base = Image.alpha_composite(base, grid_layer)

    for el in elements:
        etype = el["type"]
        opacity = int(el.get("opacity", 100))
        stroke_col = _hex_to_rgba(el.get("strokeColor", "#1e1e1e"), opacity)
        bg_col = _hex_to_rgba(el.get("backgroundColor", "transparent"), opacity)
        fill_style = el.get("fillStyle", "solid")
        stroke_style = el.get("strokeStyle", "solid")
        sw = max(1, int(round(float(el.get("strokeWidth", 2)) * S)))

        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)

        x0, y0 = tx(el["x"]), ty(el["y"])
        ew, eh = float(el.get("width", 0)) * S, float(el.get("height", 0)) * S
        x1, y1 = x0 + ew, y0 + eh

        if etype == "rectangle":
            rad = int(min(ew, eh) * 0.16) if el.get("roundness") else 0
            rad = min(rad, 16 * S)
            if bg_col[3] > 0:
                if fill_style in ("hachure", "cross-hatch"):
                    soft_fill = (bg_col[0], bg_col[1], bg_col[2], int(bg_col[3] * 0.45))
                    draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=soft_fill)
                    mask = Image.new("L", base.size, 0)
                    ImageDraw.Draw(mask).rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=255)
                    _draw_hachure(
                        layer,
                        mask,
                        (int(x0), int(y0), int(x1), int(y1)),
                        bg_col,
                        spacing=11 * S,
                        stroke_w=max(1, S),
                        cross=(fill_style == "cross-hatch"),
                    )
                else:
                    draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=bg_col)
            if stroke_style == "dashed":
                pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
                _draw_dashed_polyline(draw, pts, stroke_col, sw, dash=10 * S, gap=7 * S)
            else:
                draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=stroke_col, width=sw)

        elif etype == "ellipse":
            angle_rad = float(el.get("angle", 0.0))
            if abs(angle_rad) > 1e-4:
                pad_l = int(max(ew, eh) * 0.6) + 20 * S
                loc_w = int(math.ceil(ew + 2 * pad_l))
                loc_h = int(math.ceil(eh + 2 * pad_l))
                loc = Image.new("RGBA", (loc_w, loc_h), (0, 0, 0, 0))
                ld = ImageDraw.Draw(loc)
                bx0, by0, bx1, by1 = pad_l, pad_l, pad_l + ew, pad_l + eh
                if bg_col[3] > 0:
                    if fill_style in ("hachure", "cross-hatch"):
                        ld.ellipse(
                            [bx0, by0, bx1, by1],
                            fill=(bg_col[0], bg_col[1], bg_col[2], int(bg_col[3] * 0.45)),
                        )
                        mask = Image.new("L", loc.size, 0)
                        ImageDraw.Draw(mask).ellipse([bx0, by0, bx1, by1], fill=255)
                        _draw_hachure(loc, mask, (int(bx0), int(by0), int(bx1), int(by1)), bg_col, 11 * S, max(1, S))
                    else:
                        ld.ellipse([bx0, by0, bx1, by1], fill=bg_col)
                if stroke_style == "dashed":
                    e_pts = [
                        (pad_l + ew / 2 + (ew / 2) * math.cos(a), pad_l + eh / 2 + (eh / 2) * math.sin(a))
                        for a in [i * 2 * math.pi / 72 for i in range(73)]
                    ]
                    _draw_dashed_polyline(ld, e_pts, stroke_col, sw, dash=9 * S, gap=6 * S)
                else:
                    ld.ellipse([bx0, by0, bx1, by1], outline=stroke_col, width=sw)
                rot = loc.rotate(-math.degrees(angle_rad), resample=Image.BICUBIC, expand=False)
                px = int(round(x0 + ew / 2 - loc_w / 2))
                py = int(round(y0 + eh / 2 - loc_h / 2))
                layer.alpha_composite(rot, (px, py))
            else:
                if bg_col[3] > 0:
                    if fill_style in ("hachure", "cross-hatch"):
                        draw.ellipse(
                            [x0, y0, x1, y1],
                            fill=(bg_col[0], bg_col[1], bg_col[2], int(bg_col[3] * 0.45)),
                        )
                        mask = Image.new("L", base.size, 0)
                        ImageDraw.Draw(mask).ellipse([x0, y0, x1, y1], fill=255)
                        _draw_hachure(layer, mask, (int(x0), int(y0), int(x1), int(y1)), bg_col, 11 * S, max(1, S))
                    else:
                        draw.ellipse([x0, y0, x1, y1], fill=bg_col)
                if stroke_style == "dashed":
                    e_pts = [
                        (x0 + ew / 2 + (ew / 2) * math.cos(a), y0 + eh / 2 + (eh / 2) * math.sin(a))
                        for a in [i * 2 * math.pi / 72 for i in range(73)]
                    ]
                    _draw_dashed_polyline(draw, e_pts, stroke_col, sw, dash=9 * S, gap=6 * S)
                else:
                    draw.ellipse([x0, y0, x1, y1], outline=stroke_col, width=sw)

        elif etype == "diamond":
            cx, cy = x0 + ew / 2.0, y0 + eh / 2.0
            poly = [(cx, y0), (x1, cy), (cx, y1), (x0, cy)]
            if bg_col[3] > 0:
                draw.polygon(poly, fill=bg_col)
            if stroke_style == "dashed":
                _draw_dashed_polyline(draw, poly + [poly[0]], stroke_col, sw, dash=9 * S, gap=6 * S)
            else:
                draw.polygon(poly, outline=stroke_col, width=sw)

        elif etype in ("line", "arrow"):
            raw_pts = el.get("points", [[0, 0], [ew / S, eh / S]])
            abs_pts = [(tx(el["x"] + p[0]), ty(el["y"] + p[1])) for p in raw_pts]
            if el.get("roundness") and len(abs_pts) == 3:
                draw_pts = _sample_quadratic(abs_pts[0], abs_pts[1], abs_pts[2], steps=32)
            else:
                draw_pts = abs_pts

            if etype == "line" and bg_col[3] > 0 and len(draw_pts) >= 3:
                draw.polygon(draw_pts, fill=bg_col)

            if stroke_style == "dashed":
                _draw_dashed_polyline(draw, draw_pts, stroke_col, sw, dash=10 * S, gap=7 * S)
            else:
                draw.line(draw_pts, fill=stroke_col, width=sw, joint="curve")

            if etype == "arrow" and len(draw_pts) >= 2:
                head_sz = 11 * S
                if el.get("endArrowhead"):
                    _draw_arrowhead(draw, draw_pts[-1], draw_pts[-2], stroke_col, sw, head_sz)
                if el.get("startArrowhead"):
                    _draw_arrowhead(draw, draw_pts[0], draw_pts[1], stroke_col, sw, head_sz)

        elif etype == "text":
            txt = el.get("text", "")
            fs = int(round(float(el.get("fontSize", 16)) * S))
            ff = int(el.get("fontFamily", FONT_EXCALIFONT))
            font = _get_font(ff, fs)
            align = el.get("textAlign", "left")
            lh = float(el.get("lineHeight", 1.25))
            lines = txt.split("\n")
            line_step = fs * lh

            cid = el.get("containerId")
            parent = by_id.get(cid) if cid else None

            if parent and parent["type"] in ("rectangle", "ellipse", "diamond"):
                px0, py0 = tx(parent["x"]), ty(parent["y"])
                pw, ph = float(parent["width"]) * S, float(parent["height"]) * S
                total_h = len(lines) * line_step
                cur_y = py0 + (ph - total_h) / 2.0
                cx_box = px0 + pw / 2.0
                for line in lines:
                    bbox = font.getbbox(line) if line else (0, 0, 0, 0)
                    lw = bbox[2] - bbox[0]
                    draw.text((cx_box - lw / 2.0, cur_y), line, fill=stroke_col, font=font)
                    cur_y += line_step
            elif parent and parent["type"] == "arrow":
                raw_pts = parent.get("points", [[0, 0], [0, 0]])
                abs_pts = [(tx(parent["x"] + p[0]), ty(parent["y"] + p[1])) for p in raw_pts]
                if parent.get("roundness") and len(abs_pts) == 3:
                    mid = _sample_quadratic(abs_pts[0], abs_pts[1], abs_pts[2], steps=20)[10]
                else:
                    mid = (
                        (abs_pts[0][0] + abs_pts[-1][0]) / 2.0,
                        (abs_pts[0][1] + abs_pts[-1][1]) / 2.0,
                    )
                line_ws = [(font.getbbox(ln)[2] - font.getbbox(ln)[0]) if ln else 0 for ln in lines]
                max_lw = max(line_ws) if line_ws else 0
                total_h = len(lines) * line_step
                pad_pill = 5 * S
                draw.rounded_rectangle(
                    [
                        mid[0] - max_lw / 2.0 - pad_pill,
                        mid[1] - total_h / 2.0 - pad_pill * 0.6,
                        mid[0] + max_lw / 2.0 + pad_pill,
                        mid[1] + total_h / 2.0 + pad_pill * 0.6,
                    ],
                    radius=5 * S,
                    fill=_hex_to_rgba(bg_hex, 95),
                )
                cur_y = mid[1] - total_h / 2.0
                for line, lw in zip(lines, line_ws):
                    draw.text((mid[0] - lw / 2.0, cur_y), line, fill=stroke_col, font=font)
                    cur_y += line_step
            else:
                cur_y = y0
                for line in lines:
                    bbox = font.getbbox(line) if line else (0, 0, 0, 0)
                    lw = bbox[2] - bbox[0]
                    if align == "center":
                        lx = x0 + (ew - lw) / 2.0
                    elif align == "right":
                        lx = x0 + ew - lw
                    else:
                        lx = x0
                    draw.text((lx, cur_y), line, fill=stroke_col, font=font)
                    cur_y += line_step

        base = Image.alpha_composite(base, layer)

    out = base.convert("RGB")
    if S > 1:
        out = out.resize((w_px, h_px), Image.LANCZOS)
    p = Path(png_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    out.save(p, "PNG")
    return p


def render_excalidraw_md(
    md_path: Union[str, Path], png_path: Union[str, Path], padding: int = 44, scale: int = 2
) -> Path:
    """Render an existing uncompressed `.excalidraw.md` file to PNG for visual QA."""
    txt = Path(md_path).read_text(encoding="utf-8")
    m = re.search(r"```json\s*(\{.*\})\s*```", txt, re.S)
    if not m:
        raise ValueError(f"No uncompressed ```json block found in {md_path}")
    data = json.loads(m.group(1))
    return render_excalidraw_dict(data, png_path, padding=padding, scale=scale)
