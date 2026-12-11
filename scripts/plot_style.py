"""Shared matplotlib style for the report figures.

The palette is the Morandi colour card used in the report (eight swatches,
``#E0ECCC`` .. ``#DC7C7D``).  Only four of them carry a model identity, and the
lighter ones are used as fills so that a black-and-white print still separates
the curves by marker shape rather than by hue alone.

Import this module before creating any figure::

    from plot_style import MODEL_COLORS, MODEL_LABELS, apply_style
    apply_style()
"""

from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# ---- Morandi swatches -------------------------------------------------------
SWATCHES = {
    "sage": "#E0ECCC",
    "mist": "#DAE2DE",
    "blush": "#F1C0C0",
    "straw": "#E1E09C",
    "leaf": "#94C584",
    "amber": "#EEB56D",
    "lagoon": "#75C1D0",
    "rose": "#DC7C7D",
}

# One colour + one marker per model: hue carries identity, marker shape carries
# it again so the figure survives greyscale printing.
MODEL_STYLE = {
    "realmlp": {"color": "#DC7C7D", "marker": "o", "label": "RealMLP-TD"},
    "xgb": {"color": "#EEB56D", "marker": "s", "label": "XGB-TD"},
    "lgbm": {"color": "#75C1D0", "marker": "^", "label": "LGBM-TD"},
    "catboost": {"color": "#94C584", "marker": "D", "label": "CatBoost-TD"},
}

MODEL_ORDER = ["lgbm", "catboost", "xgb", "realmlp"]
MODEL_COLORS = {key: value["color"] for key, value in MODEL_STYLE.items()}
MODEL_LABELS = {key: value["label"] for key, value in MODEL_STYLE.items()}

# Sequential ramp for the confusion matrices: the sage swatch, lightened and
# deepened so that the 0.2 vs 0.8 contrast reads without going out of palette.
CMAP_CONFUSION = LinearSegmentedColormap.from_list(
    "morandi_sage", ["#F7FAF2", "#DFEDD3", "#AACFA1", "#6E9F68"]
)

LINE_WIDTH = 1.5
MARKER_SIZE = 4.2
SPINE_COLOR = "#4A4A4A"


def apply_style() -> None:
    """Times-compatible serif, thin spines, faint solid grid, no legend box."""
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif"],
            "mathtext.fontset": "stix",
            "font.size": 8.6,
            "axes.titlesize": 9.2,
            "axes.labelsize": 8.8,
            "legend.fontsize": 8.2,
            "xtick.labelsize": 8.0,
            "ytick.labelsize": 8.0,
            "axes.linewidth": 0.8,
            "axes.edgecolor": SPINE_COLOR,
            "axes.labelcolor": "#262626",
            "xtick.color": "#3A3A3A",
            "ytick.color": "#3A3A3A",
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.major.size": 3.0,
            "ytick.major.size": 3.0,
            "xtick.minor.size": 1.6,
            "axes.grid": True,
            "grid.color": "#D5D5D5",
            "grid.linewidth": 0.55,
            "grid.linestyle": "-",
            "grid.alpha": 0.85,
            "axes.axisbelow": True,
            "legend.frameon": False,
            "legend.handlelength": 1.8,
            "figure.dpi": 200,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.02,
        }
    )


def better_arrow(axis, text: str = "better", size: float = 7.2) -> None:
    """Draw the small corner arrow the paper uses to mark the good direction.

    Coordinates are axes fractions so the arrow survives a log x axis and any
    automatic y rescaling.
    """
    axis.annotate(
        text,
        xy=(0.045, 0.055),
        xycoords="axes fraction",
        xytext=(0.20, 0.155),
        textcoords="axes fraction",
        fontsize=size,
        color="#7A7A7A",
        ha="center",
        va="center",
        arrowprops={
            "arrowstyle": "-|>",
            "color": "#7A7A7A",
            "linewidth": 0.75,
            "shrinkA": 3,
            "shrinkB": 3,
        },
    )
