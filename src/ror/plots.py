"""Static figures for the deck (matplotlib). One palette, thin marks, recessive axes."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .metrics import drawdown_series

BLUE, ORANGE, AQUA, YELLOW, VIOLET, RED = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2", "#ec4647"
INK, INK2, GRID, GRAY = "#191919", "#666666", "#e6e6e6", "#9c9c9c"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 13, "axes.titleweight": "bold",
    "axes.titlecolor": INK, "axes.titlelocation": "left", "legend.frameon": False, "figure.dpi": 200,
    "savefig.bbox": "tight", "savefig.facecolor": "white",
})


def _save(fig, path):
    fig.savefig(path)
    plt.close(fig)


def cumulative(series: dict, path, title="", logy=False, colors=None, end_labels=True):
    colors = colors or [BLUE, ORANGE, AQUA, GRAY, VIOLET]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    for (name, r), c in zip(series.items(), colors):
        w = (1 + r.fillna(0)).cumprod()
        lw = 1.2 if c == GRAY else 2.0
        ax.plot(w.index, w.values, color=c, lw=lw, label=name)
        if end_labels:
            ax.annotate(f"{name}  {w.iloc[-1]:.2f}x", (w.index[-1], w.iloc[-1]), xytext=(6, 0),
                        textcoords="offset points", va="center", color=INK, fontsize=10)
    if logy:
        ax.set_yscale("log")
    ax.axhline(1, color=INK2, lw=0.8)
    ax.set_title(title)
    ax.set_ylabel("Growth of $1")
    ax.legend(loc="upper left")
    ax.margins(x=0.0)
    ax.set_xlim(right=ax.get_xlim()[1] + (ax.get_xlim()[1] - ax.get_xlim()[0]) * 0.18)
    _save(fig, path)


def drawdowns(series: dict, path, title=""):
    fig, ax = plt.subplots(figsize=(10, 2.8))
    for (name, r), c in zip(series.items(), [BLUE, GRAY]):
        dd = drawdown_series(r)
        ax.fill_between(dd.index, dd.values, 0, color=c, alpha=0.25 if c != GRAY else 0.15, lw=0)
        ax.plot(dd.index, dd.values, color=c, lw=1.2, label=name)
    ax.set_title(title)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.legend(loc="lower left")
    _save(fig, path)


def bucket_chart(b: pd.DataFrame, path, title=""):
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = b.index.values
    cols = [RED if v < 0 else BLUE for v in b["LH (bp)"]]
    ax.bar(x - 0.2, b["LH (bp)"], width=0.38, color=cols, label="Last half hour (15:30-16:00)")
    ax.errorbar(x - 0.2, b["LH (bp)"], yerr=1.96 * b["LH se (bp)"], fmt="none", ecolor=INK2, lw=1, capsize=2)
    ax.bar(x + 0.2, b["Next overnight (bp)"], width=0.38, color=GRAY, label="Next overnight (close -> open)")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([f"D{i}" for i in x])
    ax.set_xlabel("Decile of the 15:30 signal (rest-of-day return / its 60-day vol)   D1 = biggest down days, D10 = biggest up days")
    ax.set_ylabel("Mean return (bp)")
    ax.set_title(title)
    ax.legend(loc="upper left")
    _save(fig, path)


def bars(values: pd.Series, path, title="", ylabel="", fmt="{:.2f}", color=BLUE, hline=None, err=None):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    x = np.arange(len(values))
    cols = [color if v >= 0 else RED for v in values.values]
    ax.bar(x, values.values, color=cols, width=0.6)
    if err is not None:
        ax.errorbar(x, values.values, yerr=err.values, fmt="none", ecolor=INK2, lw=1, capsize=3)
    for i, v in enumerate(values.values):
        ax.annotate(fmt.format(v), (i, v), xytext=(0, 4 if v >= 0 else -12), textcoords="offset points",
                    ha="center", color=INK, fontsize=10)
    if hline is not None:
        ax.axhline(hline, color=INK2, lw=1, ls="--")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(values.index, rotation=0)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    _save(fig, path)


def scatter_fi(df: pd.DataFrame, path, title=""):
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.scatter(df["FI"], df["beta"] * 100, s=60, color=BLUE, edgecolor="white", lw=1.5, zorder=3)
    for _, r in df.iterrows():
        ax.annotate(r["ETF"], (r["FI"], r["beta"] * 100), xytext=(6, 4), textcoords="offset points", color=INK, fontsize=10)
    if len(df) > 2:
        b = np.polyfit(df["FI"], df["beta"] * 100, 1)
        xx = np.linspace(df["FI"].min(), df["FI"].max(), 50)
        ax.plot(xx, np.polyval(b, xx), color=ORANGE, lw=1.5, ls="--")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xlabel("LETF flow intensity  (sum of L(L-1) x LETF $ volume / ETF $ volume)")
    ax.set_ylabel("Predictive slope x100\n(last 30 min on rest of day)")
    ax.set_title(title)
    _save(fig, path)


def capacity_chart(cap: pd.DataFrame, path, title=""):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(cap["AUM ($)"], cap["Net Sharpe"], color=BLUE, lw=2, marker="o", ms=6)
    ax.set_xscale("log")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xlabel("Strategy AUM ($, log scale)")
    ax.set_ylabel("Net Sharpe after sqrt-impact")
    ax.set_title(title)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"${v / 1e9:.0f}B" if v >= 1e9 else f"${v / 1e6:.0f}M"))
    _save(fig, path)


def event_chart(es: pd.DataFrame, path, title=""):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = es.index.values
    ax.axvspan(-0.5, x.max() + 0.5, color=BLUE, alpha=0.05, lw=0)
    ax.errorbar(x, es["mean"], yerr=1.96 * es["se"], fmt="o", color=BLUE, ecolor=GRAY, ms=6, capsize=2)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.axvline(-0.5, color=ORANGE, lw=1.5, ls="--")
    ax.annotate("LETF launch", (-0.4, ax.get_ylim()[1]), va="top", color=ORANGE, fontsize=10)
    ax.set_xlabel("Quarters relative to the first single-stock LETF launch")
    ax.set_ylabel("EOD slope: treated - controls\n(bp per 1-sd signal)")
    ax.set_title(title)
    _save(fig, path)


def cost_chart(df: pd.DataFrame, path, title=""):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(df.index, df["Sharpe"], color=BLUE, lw=2, marker="o", ms=6)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xlabel("Round-trip cost assumption (bp per unit traded)")
    ax.set_ylabel("Net Sharpe")
    ax.set_title(title)
    _save(fig, path)


def timeseries(s: pd.Series, path, title="", ylabel="", color=BLUE):
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.plot(s.index, s.values, color=color, lw=2)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    _save(fig, path)
