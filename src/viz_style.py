"""
Shared chart styling.

One place for the palette and the mark specs, so every figure in the project and
the HTML dashboard read as a single system rather than a pile of defaults.

Design rules applied throughout:
  * categorical hues are assigned in a fixed order, never cycled
  * sequential (magnitude) encoding uses ONE hue, light -> dark
  * never two y-scales on one plot - two measures of different scale get two charts
  * thin marks, hairline solid gridlines, generous padding
  * labels wear text colours, never the series colour
  * labels are selective: the endpoint or the extreme, never a number on every point
"""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# --- Categorical palette (fixed order) -------------------------------------
SERIES = [
    "#257de0",  # 1 blue
    "#f47230",  # 2 orange
    "#00b894",  # 3 aqua
    "#f2a600",  # 4 yellow
    "#ee7fac",  # 5 magenta
    "#008a17",  # 6 green
    "#6a4ce2",  # 7 violet
    "#ec4647",  # 8 red
]

# --- Sequential ramp: one hue, light -> dark -------------------------------
BLUE_RAMP = [
    "#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1",
    "#519ced", "#338ced", "#257de0", "#2370cd", "#1b64be",
    "#1757ac", "#0f4a96", "#0e3d7e",
]

# --- Status (reserved - only ever means good/bad) --------------------------
STATUS = {
    "good": "#0aac23",
    "warning": "#fbb315",
    "serious": "#f18a59",
    "critical": "#dc3c3d",
}

# --- Chrome and ink ---------------------------------------------------------
SURFACE = "#ffffff"
PAGE = "#f9f9f9"
INK = "#191919"
INK_SECONDARY = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"

FONT_STACK = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]


def apply_style() -> None:
    """Set the global matplotlib defaults for every figure in this project."""
    mpl.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.family": "sans-serif",
        "font.sans-serif": FONT_STACK,
        "font.size": 10,
        "text.color": INK,

        "axes.edgecolor": AXIS,
        "axes.linewidth": 1.0,
        "axes.labelcolor": INK_SECONDARY,
        "axes.labelsize": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "600",
        "axes.titlecolor": INK,
        "axes.titlelocation": "left",
        "axes.titlepad": 14,
        "axes.spines.top": False,
        "axes.spines.right": False,

        # Hairline, solid, recessive. Never dashed - dashing reads as a threshold.
        "grid.color": GRID,
        "grid.linewidth": 1.0,
        "grid.linestyle": "-",

        "xtick.color": INK_SECONDARY,
        "ytick.color": INK_SECONDARY,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "xtick.direction": "out",
        "ytick.direction": "out",

        "legend.frameon": False,
        "legend.fontsize": 9,
        "legend.labelcolor": INK_SECONDARY,

        "lines.linewidth": 2.0,      # 2px lines
        "lines.solid_capstyle": "round",
        "lines.solid_joinstyle": "round",
        "lines.markersize": 5,       # >= 8px diameter

        "figure.dpi": 110,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
    })


def style_axes(ax, xgrid: bool = False, ygrid: bool = True) -> None:
    """Apply the recessive grid and keep the axis rules hairline."""
    ax.set_axisbelow(True)
    ax.grid(axis="y", visible=ygrid)
    ax.grid(axis="x", visible=xgrid)
    ax.tick_params(length=0)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(AXIS)
        ax.spines[spine].set_linewidth(1.0)


def titles(ax, title: str, subtitle: str = "") -> None:
    """
    Set a title with a subtitle underneath it, without the two colliding.

    Matplotlib has no subtitle concept, so the title is pushed up by a fixed pad
    and the subtitle is drawn in the gap in the secondary ink.
    """
    ax.set_title(title, pad=34 if subtitle else 14)
    if subtitle:
        ax.text(0, 1.035, subtitle, transform=ax.transAxes,
                fontsize=9, color=INK_SECONDARY, va="bottom", ha="left")


def legend_handles(labels_colours) -> list:
    """
    Build explicit legend swatches.

    Needed because `round_barh` hides the original bar artists, which would
    otherwise leave the legend with labels and no colour keys - and identity
    must never rest on position alone.
    """
    return [
        plt.Rectangle((0, 0), 1, 1, facecolor=colour, edgecolor="none", label=label)
        for label, colour in labels_colours
    ]


def round_barh(ax, bars) -> None:
    """
    Redraw horizontal bars with a rounded data-end and a square baseline.

    Matplotlib draws plain rectangles; the mark spec asks for a rounded
    data-end anchored square at the baseline. Each bar is replaced with a
    rounded box, then a square patch is laid over the baseline end to undo the
    rounding on that side.
    """
    for bar in bars:
        x, y = bar.get_xy()
        width, height = bar.get_width(), bar.get_height()
        if width <= 0:
            continue
        colour = bar.get_facecolor()
        zorder = bar.get_zorder()
        bar.set_visible(False)

        # Corner radius in data units, capped so short bars stay readable.
        pad = min(height * 0.16, width * 0.45)

        ax.add_patch(FancyBboxPatch(
            (x + pad, y + pad),
            max(width - 2 * pad, 1e-9), height - 2 * pad,
            boxstyle=f"round,pad={pad},rounding_size={pad}",
            linewidth=0, facecolor=colour, mutation_aspect=1,
            clip_on=False, zorder=zorder,
        ))
        # Square off the baseline end.
        ax.add_patch(plt.Rectangle(
            (x, y), pad * 1.2, height,
            linewidth=0, facecolor=colour, clip_on=False, zorder=zorder,
        ))


def gbp(value: float, decimals: int = 0) -> str:
    """Compact GBP label: 12.9K / 4.2M."""
    for threshold, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= threshold:
            return f"£{value / threshold:,.1f}{suffix}"
    return f"£{value:,.{decimals}f}"


def save(fig, path, title: str = "") -> None:
    """Write a figure and report it."""
    fig.savefig(path)
    plt.close(fig)
    print(f"  {path.name:<46}{title}")
