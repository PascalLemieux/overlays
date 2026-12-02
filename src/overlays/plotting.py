"""Shared figure style for the series, sized for LinkedIn (1680 x 1200 px). The same style as the jumps series."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

FIGURES = Path(__file__).resolve().parents[2] / "figures"

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"

# Every chart is this size in inches: 1680 x 1200 px at 200 dpi. Change the
# width here and the side margins below, which are in inches, stay as they are.
FIGSIZE = (8.4, 6.0)
TITLE_LEFT = 0.48


def set_style() -> None:
    """Apply the series style to matplotlib."""
    mpl.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "figure.dpi": 100, "savefig.dpi": 200,
        "font.family": "DejaVu Sans", "font.size": 11,
        "text.color": INK, "axes.labelcolor": INK_2,
        "xtick.color": MUTED, "ytick.color": MUTED,
        "xtick.labelcolor": INK_2, "ytick.labelcolor": INK_2,
        "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y",
        "grid.color": GRID, "grid.linewidth": 0.8,
        "lines.linewidth": 2.0, "lines.markersize": 7,
        "legend.frameon": False, "mathtext.fontset": "cm",
    })


def save(fig: plt.Figure, name: str) -> Path:
    """Save a figure to ``figures/<name>.png`` at 200 dpi."""
    FIGURES.mkdir(exist_ok=True)
    path = FIGURES / f"{name}.png"
    fig.savefig(path)
    return path


def _frame(fig: plt.Figure, left: float, right: float, **kwargs) -> None:
    """Place the plot area with side margins in inches, so they hold at any figure width."""
    width = fig.get_figwidth()
    fig.subplots_adjust(left=left / width, right=1 - right / width, **kwargs)


def titled(fig: plt.Figure, title: str, subtitle: str) -> None:
    """Left-aligned title and subtitle above the plot area."""
    x = TITLE_LEFT / fig.get_figwidth()
    fig.text(x, 0.955, title, fontsize=16, fontweight="bold", color=INK, va="top")
    fig.text(x, 0.905, subtitle, fontsize=11, color=INK_2, va="top")


def render_equation(latex: str, name: str, caption: str | None = None, fontsize: int = 26) -> Path:
    """Render one equation as an image, since LinkedIn does not display LaTeX."""
    fig = plt.figure(figsize=(6, 2.2))
    fig.text(0.5, 0.58 if caption else 0.5, f"${latex}$", fontsize=fontsize,
             ha="center", va="center", color=INK)
    if caption:
        fig.text(0.5, 0.14, caption, fontsize=11, ha="center", va="center", color=INK_2)
    path = save(fig, name)
    plt.close(fig)
    return path


def _end_labels(ax, points: dict, min_gap_pt: float = 11.0) -> None:
    """Direct labels at the last point of each series, pushed apart if they collide."""
    names = sorted(points, key=lambda k: points[k][1])
    y_pix = [ax.transData.transform((points[k][0], points[k][1]))[1] for k in names]
    offsets = [0.0] * len(names)
    dpi_scale = ax.figure.dpi / 72.0
    for j in range(1, len(names)):
        gap = (y_pix[j] + offsets[j]) - (y_pix[j - 1] + offsets[j - 1])
        if gap < min_gap_pt * dpi_scale:
            offsets[j] += min_gap_pt * dpi_scale - gap
    for name, off in zip(names, offsets):
        x, y = points[name]
        ax.annotate(name, (x, y), xytext=(9, off / dpi_scale), textcoords="offset points",
                    fontsize=9.5, color=INK, va="center")


def line_plot(series: list[dict], title: str, subtitle: str, xlabel: str, ylabel: str,
              bands: list[dict] | None = None, reference: float | None = None,
              xticks: list[float] | None = None, xticklabels: list[str] | None = None,
              yticks: list[float] | None = None, yformat: str = "{:g}", logx: bool = False, logy: bool = False,
              left: float = 0.90, vlines: list[dict] | None = None, ylim: tuple | None = None,
              xlim: tuple | None = None) -> plt.Figure:
    """Lines against a numeric axis, with the legend above the plot.

    ``series`` items: ``{"name", "x", "y", "color", "lw", "ls", "marker", "ms",
    "labels", "offset", "offsets"}``. ``labels``, one string per point, writes
    each beside its point: a path through named states. ``offset`` moves all
    the labels of a series, ``offsets`` each one, in points. ``bands`` items: ``{"x", "lo", "hi",
    "color"}`` shade an interval around a line. ``vlines`` items: ``{"x",
    "text"}`` mark a place on the horizontal axis.
    """
    fig, ax = plt.subplots(figsize=FIGSIZE)
    rows = len({s["name"] for s in series})
    _frame(fig, left=left, right=0.34, top=0.78 - 0.035 * max(rows - 2, 0), bottom=0.12)
    for b in bands or []:
        ax.fill_between(b["x"], b["lo"], b["hi"], color=b["color"], alpha=0.16, lw=0, zorder=1)
    if reference is not None:
        ax.axhline(reference, color=MUTED, lw=1.0, ls=(0, (4, 3)), zorder=1)
    for v in vlines or []:
        ax.axvline(v["x"], color=MUTED, lw=1.0, ls=(0, (2, 3)), zorder=1)
        ax.annotate(v["text"], (v["x"], 1.0), xycoords=("data", "axes fraction"), xytext=(4, -4),
                    textcoords="offset points", fontsize=8.5, color=INK_2, va="top", ha="left")
    for s in series:
        ax.plot(s["x"], s["y"], color=s["color"], lw=s.get("lw", 2.0), ls=s.get("ls", "-"), marker=s.get("marker"),
                markersize=s.get("ms", 6), markeredgecolor=SURFACE, markeredgewidth=1.0, zorder=s.get("zorder", 3))
        offsets = s.get("offsets") or [s.get("offset", (7, 6))] * len(s.get("labels", []))
        for x, y, label, offset in zip(s["x"], s["y"], s.get("labels", []), offsets):
            if not label:
                continue
            ax.annotate(label, (x, y), xytext=offset, textcoords="offset points", fontsize=9,
                        color=INK_2, va="center", ha="left", zorder=5,
                        bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1.0, alpha=0.85))
    if logx:
        ax.set_xscale("log")
    if logy:
        ax.set_yscale("log")
    if xticks is not None:
        ax.set_xticks(xticks)
        ax.set_xticklabels(xticklabels or [f"{v:g}" for v in xticks])
        ax.minorticks_off()
    if yticks is not None:
        ax.set_yticks(yticks)
        ax.minorticks_off()
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: yformat.format(v)))
    if ylim:
        ax.set_ylim(*ylim)
    if xlim:
        ax.set_xlim(*xlim)
    ax.grid(axis="x", lw=0.6)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    handles, seen = [], set()
    for s in series:
        if s["name"] not in seen:
            seen.add(s["name"])
            handles.append(mpl.lines.Line2D([], [], color=s["color"], lw=s.get("lw", 2.0), ls=s.get("ls", "-"),
                                            marker=s.get("marker"), markersize=s.get("ms", 6),
                                            markeredgecolor=SURFACE, label=s["name"]))
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.03), ncol=1, fontsize=9,
              handlelength=2.2, borderaxespad=0, labelspacing=0.35)
    titled(fig, title, subtitle)
    return fig


# --------------------------------------------------------------------------
# Overlays
# --------------------------------------------------------------------------

def equity_and_exposure(curves: list[dict], exposure: list[dict], title: str, subtitle: str,
                        ylabel: str = "Value of 1 dollar invested", exposure_label: str = "Exposure, share of value",
                        yticks: list[float] | None = None, notes: list[dict] | None = None) -> plt.Figure:
    """Equity curves on a log scale above, exposure paths below, on one time axis.

    ``curves`` items: ``{"name", "y" (a Series), "color", "lw"}``. ``exposure`` items:
    ``{"name", "y", "color", "line"}``, drawn as filled areas from zero, or as thin
    lines when ``line`` is true. ``notes`` items: ``{"x", "y", "text"}`` annotate the top panel.
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=FIGSIZE, sharex=True, gridspec_kw={"height_ratios": [2.6, 1]})
    _frame(fig, left=0.78, right=0.30, top=0.765, bottom=0.08, hspace=0.16)
    for c in curves:
        ax1.plot(c["y"].index, c["y"].to_numpy(), color=c["color"], lw=c.get("lw", 1.6), zorder=c.get("zorder", 3))
    ax1.set_yscale("log")
    ax1.minorticks_off()
    if yticks is not None:
        ax1.set_yticks(yticks)
    ax1.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax1.set_ylabel(ylabel)
    for n in notes or []:
        ax1.annotate(n["text"], (n["x"], n["y"]), xytext=n.get("offset", (0, 10)), textcoords="offset points",
                     fontsize=8.5, color=INK_2, ha=n.get("ha", "center"), va="bottom",
                     arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    for e in exposure:
        if e.get("line"):
            ax2.plot(e["y"].index, e["y"].to_numpy(), color=e["color"], lw=e.get("lw", 0.6), zorder=3)
        else:
            ax2.fill_between(e["y"].index, 0, e["y"].to_numpy(), color=e["color"], alpha=e.get("alpha", 0.35), lw=0,
                             step="post", zorder=2)
    ax2.set_ylim(0, 1.05)
    ax2.set_yticks([0, 0.5, 1.0])
    ax2.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(xmax=1, decimals=0))
    ax2.set_title(exposure_label, loc="left", fontsize=9.5, color=INK_2)
    ax2.xaxis.set_major_locator(mpl.dates.YearLocator())
    ax2.xaxis.set_major_formatter(mpl.dates.DateFormatter("%Y"))
    handles = [mpl.lines.Line2D([], [], color=c["color"], lw=2.0, label=c["name"]) for c in curves]
    handles += [mpl.patches.Patch(color=e["color"], alpha=e.get("alpha", 0.35), label=e["name"]) if not e.get("line")
                else mpl.lines.Line2D([], [], color=e["color"], lw=1.2, label=e["name"]) for e in exposure if e.get("name")]
    ax1.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.03), ncol=3, fontsize=9,
               handlelength=1.8, borderaxespad=0, columnspacing=1.4)
    titled(fig, title, subtitle)
    return fig


def year_panels(years: list, series: list[dict], title: str, subtitle: str,
                top_label: str, bottom_label: str) -> plt.Figure:
    """Two panels of bars by calendar year: ``series`` items ``{"name", "top", "bottom", "color"}``.

    The top panel is read up and down from zero (a yearly return), the bottom one down
    from zero (a loss, such as the worst drawdown inside the year, passed as a positive number).
    """
    fig, (top, bottom) = plt.subplots(2, 1, figsize=FIGSIZE, sharex=True, gridspec_kw={"height_ratios": [1.25, 1]})
    _frame(fig, left=1.05, right=0.24, top=0.765, bottom=0.07, hspace=0.12)
    x = np.arange(len(years))
    w = 0.8 / len(series)
    for j, s in enumerate(series):
        dx = x - 0.4 + (j + 0.5) * w
        top.bar(dx, s["top"], width=w - 0.04, color=s["color"], label=s["name"], zorder=3)
        bottom.bar(dx, -np.asarray(s["bottom"], dtype=float), width=w - 0.04, color=s["color"], zorder=3)
    for ax, label in ((top, top_label), (bottom, bottom_label)):
        ax.axhline(0, color=AXIS, lw=0.8, zorder=2)
        ax.set_ylabel(label)
        ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%" if v else "0"))
    bottom.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%" if v else "0"))
    bottom.set_xticks(x, [str(y) for y in years])
    bottom.tick_params(axis="x", length=0)
    top.legend(loc="lower left", bbox_to_anchor=(0.0, 1.03), ncol=len(series), fontsize=9,
               handlelength=1.2, columnspacing=1.4, borderaxespad=0)
    titled(fig, title, subtitle)
    return fig


def stacked_panels(panels: list[dict], title: str, subtitle: str, height_ratios: list[float] | None = None,
                   legend_cols: int = 2) -> plt.Figure:
    """Panels of lines on one shared time axis, one legend above them all.

    ``panels`` items: ``{"lines": [{"name", "x", "y", "color", "lw", "ls", "alpha"}],
    "ylabel", "logy", "yticks", "yformat", "reference", "ylim", "fill": [{"x", "lo", "hi", "color"}]}``.
    A line without a name is drawn but kept out of the legend.
    """
    n = len(panels)
    fig, axes = plt.subplots(n, 1, figsize=FIGSIZE, sharex=True,
                             gridspec_kw={"height_ratios": height_ratios or [1] * n})
    axes = np.atleast_1d(axes)
    _frame(fig, left=0.95, right=0.30, top=0.745, bottom=0.08, hspace=0.14)
    handles = []
    for ax, p in zip(axes, panels):
        for f in p.get("fill", []):
            ax.fill_between(f["x"], f["lo"], f["hi"], color=f["color"], alpha=f.get("alpha", 0.25), lw=0, zorder=1)
        if p.get("reference") is not None:
            ax.axhline(p["reference"], color=MUTED, lw=1.0, ls=(0, (4, 3)), zorder=1)
        for s in p["lines"]:
            h, = ax.plot(s["x"], s["y"], color=s["color"], lw=s.get("lw", 1.8), ls=s.get("ls", "-"),
                         alpha=s.get("alpha", 1.0), zorder=s.get("zorder", 3))
            if s.get("name"):
                h.set_label(s["name"])
                handles.append(h)
        if p.get("logy"):
            ax.set_yscale("log")
        if p.get("yticks") is not None:
            ax.set_yticks(p["yticks"])
            ax.minorticks_off()
        fmt = p.get("yformat", "{:g}")
        ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _, fmt=fmt: fmt.format(v)))
        if p.get("ylim"):
            ax.set_ylim(*p["ylim"])
        ax.set_ylabel(p.get("ylabel", ""))
        ax.grid(axis="x", lw=0.6)
    axes[0].legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.03), ncol=legend_cols, fontsize=9,
                   handlelength=2.0, borderaxespad=0, labelspacing=0.35, columnspacing=1.4)
    titled(fig, title, subtitle)
    return fig


def cppi_coin_panel(hist: dict, bars: dict, strip: dict, title: str, subtitle: str) -> plt.Figure:
    """Post 5: what a CPPI coin looks like.

    ``hist``: ``{"raw", "cppi", "bins", "xlabel", "names": (raw name, cppi name)}``, two
    return samples drawn as step histograms on a log count scale. ``bars``: ``{"labels",
    "values", "colors", "ylabel"}``. ``strip``: ``{"matrix" (coins x days), "coins", "dates",
    "label"}``, drawn as a heat strip of exposures.
    """
    fig = plt.figure(figsize=FIGSIZE)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 1], width_ratios=[1.25, 1],
                          left=0.82 / FIGSIZE[0], right=1 - 0.30 / FIGSIZE[0], top=0.76, bottom=0.08, hspace=0.42, wspace=0.32)
    ax1, ax2, ax3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])
    for sample, color, name, lw in ((hist["raw"], MUTED, hist["names"][0], 1.3), (hist["cppi"], BLUE, hist["names"][1], 1.8)):
        ax1.hist(sample, bins=hist["bins"], histtype="step", color=color, lw=lw, label=name)
    ax1.set_yscale("log")
    ax1.set_xlabel(hist["xlabel"])
    ax1.set_ylabel("Days (log scale)")
    ax1.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:g}%"))
    ax1.legend(loc="lower left", bbox_to_anchor=(0.0, 1.02), ncol=1, fontsize=8.5, borderaxespad=0, handlelength=1.6)
    x = np.arange(len(bars["labels"]))
    ax2.bar(x, bars["values"], color=bars["colors"], width=0.7, zorder=3)
    for xi, v in zip(x, bars["values"]):
        ax2.annotate(f"{v:.2f}", (xi, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8.5, color=INK_2)
    ax2.set_xticks(x, bars["labels"], fontsize=8.5)
    ax2.tick_params(axis="x", length=0)
    ax2.set_ylabel(bars["ylabel"])
    ax2.set_ylim(0, 1)
    im = ax3.imshow(strip["matrix"], aspect="auto", cmap="Blues", vmin=0, vmax=1, interpolation="nearest",
                    extent=[mpl.dates.date2num(strip["dates"][0]), mpl.dates.date2num(strip["dates"][-1]), len(strip["coins"]) - 0.5, -0.5])
    ax3.xaxis_date()
    ax3.set_yticks(range(len(strip["coins"])), strip["coins"], fontsize=7.5)
    ax3.tick_params(axis="y", length=0)
    ax3.grid(False)
    ax3.set_title(strip["label"], fontsize=9.5, color=INK_2, loc="left", pad=4)
    cb = fig.colorbar(im, ax=ax3, fraction=0.025, pad=0.01)
    cb.ax.yaxis.set_major_formatter(mpl.ticker.PercentFormatter(1.0, decimals=0))
    cb.ax.tick_params(labelsize=7.5)
    cb.outline.set_visible(False)
    titled(fig, title, subtitle)
    return fig


def bucket_grid(panels: list[dict], names: tuple[str, str], title: str, subtitle: str, ncols: int = 4,
                ylabel: str = "Average outcome (standard deviations)") -> plt.Figure:
    """Post 6: one small panel per feature, buckets from low to high, two bars per bucket.

    ``panels`` items: ``{"title", "a", "b", "labels"}``, one value per bucket (``labels``
    optional: low to high by default); ``names`` the two
    outcomes drawn as ``a`` (blue) and ``b`` (orange). All panels share the y axis.
    """
    n = len(panels)
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=FIGSIZE, sharey=True)
    _frame(fig, left=0.80, right=0.20, top=0.80, bottom=0.07, hspace=0.62, wspace=0.12)
    for ax, p in zip(axes.flat, panels):
        x = np.arange(len(p["a"]))
        ax.bar(x - 0.19, p["a"], width=0.38, color=BLUE, zorder=3, label=names[0])
        ax.bar(x + 0.19, p["b"], width=0.38, color=ORANGE, zorder=3, label=names[1])
        ax.axhline(0, color=AXIS, lw=0.8, zorder=2)
        ax.set_title(p["title"], fontsize=8.6, color=INK, loc="left", pad=3)
        ax.set_xticks(x, p.get("labels", ["low"] + [""] * (len(x) - 2) + ["high"]), fontsize=7.5)
        ax.tick_params(axis="x", length=0)
        ax.tick_params(axis="y", labelsize=7.5)
    for ax in list(axes.flat)[n:]:
        ax.set_visible(False)
    for row in axes:
        row[0].set_ylabel("")
    fig.text(0.18 / FIGSIZE[0], 0.435, ylabel, rotation=90, va="center", fontsize=9.5, color=INK_2)
    axes.flat[0].legend(loc="lower left", bbox_to_anchor=(0.0, 1.32), ncol=2, fontsize=9, borderaxespad=0, handlelength=1.2)
    titled(fig, title, subtitle)
    return fig


def importance_bars(left: dict, right: dict, title: str, subtitle: str, xlabel: str) -> plt.Figure:
    """Post 6: two horizontal bar charts side by side, ``{"title", "labels", "values", "color"}`` each, largest at the top."""
    fig, axes = plt.subplots(1, 2, figsize=FIGSIZE)
    _frame(fig, left=2.05, right=0.25, top=0.78, bottom=0.10, wspace=1.15)
    for ax, p in zip(axes, (left, right)):
        y = np.arange(len(p["labels"]))[::-1]
        ax.barh(y, p["values"], color=p["color"], height=0.68, zorder=3)
        ax.set_yticks(y, p["labels"], fontsize=8.5)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", lw=0)
        ax.grid(axis="x", lw=0.6)
        ax.axvline(0, color=AXIS, lw=0.8)
        ax.set_title(p["title"], fontsize=10.5, color=INK, loc="left", pad=6)
        ax.set_xlabel(xlabel, fontsize=9)
        ax.tick_params(axis="x", labelsize=8)
    titled(fig, title, subtitle)
    return fig


def response_panels(panels: list[dict], title: str, subtitle: str, xlabel: str) -> plt.Figure:
    """Post 7: what a policy chooses as one input changes, one panel per output, side by side.

    ``panels`` items: ``{"title", "ylabel", "logy", "yticks", "reference", "lines": [{"name", "x", "y", "lo", "hi", "color"}]}``.
    ``lo`` and ``hi`` (optional) shade the spread across seeds.
    """
    fig, axes = plt.subplots(1, len(panels), figsize=FIGSIZE)
    _frame(fig, left=0.85, right=0.30, top=0.74, bottom=0.11, wspace=0.32)
    handles = []
    for ax, p in zip(np.atleast_1d(axes), panels):
        if p.get("reference") is not None:
            ax.axhline(p["reference"], color=MUTED, lw=1.0, ls=(0, (4, 3)), zorder=1)
        for s in p["lines"]:
            if s.get("lo") is not None:
                ax.fill_between(s["x"], s["lo"], s["hi"], color=s["color"], alpha=0.15, lw=0, zorder=1)
            h, = ax.plot(s["x"], s["y"], color=s["color"], lw=s.get("lw", 2.0), zorder=3)
            if s.get("name") and ax is np.atleast_1d(axes)[0]:
                h.set_label(s["name"])
                handles.append(h)
        if p.get("logy"):
            ax.set_yscale("log")
        if p.get("yticks") is not None:
            ax.set_yticks(p["yticks"])
            ax.minorticks_off()
            ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_title(p["title"], fontsize=10.5, color=INK, loc="left", pad=6)
        ax.set_ylabel(p.get("ylabel", ""))
        ax.set_xlabel(xlabel, fontsize=9.5)
        ax.grid(axis="x", lw=0.6)
    np.atleast_1d(axes)[0].legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.10), ncol=len(handles), fontsize=9,
                                  borderaxespad=0, handlelength=1.6, columnspacing=1.4)
    titled(fig, title, subtitle)
    return fig
