"""One look for every figure in the guide.

    from style import *          # in figures/chN.py
    fig, ax = plt.subplots(figsize=(W, 3.0))
    ...
    save(fig, "ch4_cog_window")  # -> ../fig/ch4_cog_window.svg

Black ink on white, and colour only for the thing a figure is about, always
in this order: BLUE first, ORANGE for a second thing, AQUA for a third. Text
is in the ink colours, never in a series colour. Thai in a figure is fine -
the text is kept as text in the SVG and shaped by the browser at print time,
in the same IBM Plex faces as the body - but technical terms stay in English,
as in the body.

A figure made from simulated or computed numbers says so on the figure
itself: stamp(fig, "simulated · 2000 trials per point").
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402,F401
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
FIG = HERE.parent / "fig"

if os.environ.get("GUIDE_LANG") == "en":        # the English edition: same scripts, translated labels
    from english import english
    from matplotlib.text import Text

    FIG = FIG / "en"
    _set_text = Text.set_text
    Text.set_text = lambda self, s: _set_text(self, english(s))

W = 6.69            # the text column, inches (170 mm)

INK, SOFT, MUTED, HAIR, TINT = "#111111", "#3a3a3a", "#6b6b6b", "#d9d9d9", "#f4f4f4"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"    # a validated categorical order: keep it
SERIES = [BLUE, ORANGE, AQUA]

plt.rcParams.update({
    "font.family": ["IBM Plex Sans", "IBM Plex Sans Thai"],
    "font.size": 8.6,
    "svg.fonttype": "none",           # text stays text: the browser shapes Thai and uses the real fonts
    "axes.edgecolor": INK, "axes.linewidth": 0.7, "axes.labelcolor": SOFT, "axes.labelsize": 8.6,
    "axes.titlesize": 9.4, "axes.titleweight": "semibold", "axes.titlelocation": "left", "axes.titlepad": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": False, "grid.color": HAIR, "grid.linewidth": 0.6,
    "xtick.color": SOFT, "ytick.color": SOFT, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 3, "ytick.major.size": 3,
    "lines.linewidth": 1.6, "lines.markersize": 4.5,
    "legend.frameon": False, "legend.fontsize": 8.2,
    "figure.facecolor": "white", "savefig.facecolor": "white",
    "image.cmap": "gray", "image.interpolation": "nearest",
    "mathtext.fontset": "dejavusans",
})


def save(fig, name: str, pad: float = 0.06) -> Path:
    FIG.mkdir(exist_ok=True)
    out = FIG / f"{name}.svg"
    fig.savefig(out, bbox_inches="tight", pad_inches=pad)
    if FIG.name == "en" and (left := re.findall(r">([^<]*[\u0e00-\u0e7f][^<]*)<", out.read_text())):
        raise SystemExit(f"{name}: add English for {left} to figures/english.py")
    plt.close(fig)
    print(f"  {out.name}")
    return out


def stamp(fig, text: str, size: float = 7.2):
    """Small grey words at the top right: where the numbers came from, for a
    figure that is simulated, computed or estimated rather than measured."""
    fig.text(0.995, 0.995, text, ha="right", va="top", fontsize=size, color=MUTED)


def diagram(w: float = W, h: float = 2.4, xlim=(0, 100), ylim=(0, 40)):
    """A blank canvas for boxes and arrows, in its own units."""
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("auto")
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    return fig, ax


def box(ax, x, y, w, h, text, sub: str = "", fill="white", edge=INK, color=INK, lw=0.9,
        size=8.6, weight="semibold", round_=0.6):
    """A labelled box whose lower-left corner is (x, y)."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={round_}",
                                fc=fill, ec=edge, lw=lw, zorder=2))
    if sub:
        ax.text(x + w / 2, y + h * 0.62, text, ha="center", va="center", fontsize=size,
                fontweight=weight, color=color, zorder=3)
        ax.text(x + w / 2, y + h * 0.27, sub, ha="center", va="center", fontsize=size - 1.6,
                color=MUTED if color == INK else color, zorder=3)
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size,
                fontweight=weight, color=color, zorder=3)


def arrow(ax, p0, p1, text: str = "", color=INK, lw=0.9, style="-|>", rad=0.0, size=7.6, dy=1.2):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=8, lw=lw, color=color,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0, zorder=4))
    if text:
        ax.text((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + dy, text, ha="center", va="bottom",
                fontsize=size, color=MUTED, zorder=5)


def tex(ax, x, y, formula, size=10.5, color=INK):
    """A formula in Computer Modern, centred on (x, y), to match the formulas in the
    text. Drawn as outlines: an SVG used as an image cannot load the math fonts."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    from matplotlib.transforms import Affine2D, ScaledTranslation
    path = TextPath((0, 0), f"${formula}$", size=size, prop=FontProperties(math_fontfamily="cm"))
    b = path.get_extents()
    fig = ax.figure
    at = (Affine2D().translate(-(b.x0 + b.x1) / 2, -(b.y0 + b.y1) / 2).scale(1 / 72)
          + fig.dpi_scale_trans + ScaledTranslation(x, y, ax.transData))
    from matplotlib.patches import PathPatch
    ax.add_patch(PathPatch(path, fc=color, ec="none", lw=0, transform=at, zorder=6, clip_on=False))


def note(ax, x, y, text, size=7.8, color=MUTED, ha="left", va="center", **kw):
    ax.text(x, y, text, fontsize=size, color=color, ha=ha, va=va, **kw)


def pixel_grid(ax, a, fmt="{:.0f}", cmap="gray_r", size=6.4, vmax=None):
    """A small array as a grid of cells with the value written in each."""
    a = np.asarray(a)
    vm = vmax if vmax is not None else float(a.max()) or 1.0
    ax.imshow(a, cmap=cmap, vmin=0, vmax=vm)
    for (r, c), v in np.ndenumerate(a):
        dark = (v / vm > 0.55) if cmap == "gray_r" else (v / vm < 0.45)
        ax.text(c, r, fmt.format(v), ha="center", va="center", fontsize=size,
                color="white" if dark else INK)
    ax.set_xticks(np.arange(-0.5, a.shape[1]), minor=True)
    ax.set_yticks(np.arange(-0.5, a.shape[0]), minor=True)
    ax.grid(which="minor", color=HAIR, linewidth=0.5)
    ax.tick_params(which="both", length=0)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_linewidth(0.6)
