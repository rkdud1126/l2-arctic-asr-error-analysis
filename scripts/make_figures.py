#!/usr/bin/env python3
"""Create figures directly from the experiment result files.

Inputs (relative to the repository/project root):
  results/annotated1200_base_metrics.txt
  results/annotated1200_tiny_metrics.txt
  results/phone_errors.csv
  results/analysis_base.txt

Outputs:
  figures/fig1_wer_by_l1_model.png
  figures/fig2_phone_error_counts.png
  figures/fig3_word_error_rates.png
"""

import csv
import re
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

# Prefer a Korean-capable font when available; fall back gracefully.
for font_path in (
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
):
    if Path(font_path).exists():
        font_manager.fontManager.addfont(font_path)
for candidate in ("Noto Sans CJK KR", "Noto Sans KR", "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans CJK JP"):
    if any(candidate == f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = candidate
        break
plt.rcParams["axes.unicode_minus"] = False

COLORS = {
    "mandarin": "#8A9BA8",  # muted slate
    "korean": "#7FA6A3",    # muted teal
    "sub": "#93A5B8",
    "del": "#C2A6A0",       # muted rose
    "add": "#A8B79A",       # muted sage
    "neutral": "#B8BCC0",
    "dark": "#3F464D",
}


def style_ax(ax, ylabel):
    ax.set_ylabel(ylabel, color=COLORS["dark"], fontsize=11)
    ax.tick_params(colors=COLORS["dark"], labelsize=11)
    ax.grid(axis="y", color="#E3E6E8", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#C9CED2")


def add_source(fig, text):
    fig.text(0.01, 0.01, text, fontsize=8.5, color="#6B737A", ha="left", va="bottom")


def label_bars(ax, bars, fmt="{:.2f}%", offset=0.35, fontsize=11):
    for bar in bars:
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            height + offset,
            fmt.format(height),
            ha="center",
            va="bottom",
            fontsize=fontsize,
            color=COLORS["dark"],
        )


def read_wer():
    """Return {(model, l1): WER percent} parsed from metric files."""
    wer = {}
    pattern = re.compile(r"L1=(Mandarin|Korean)\s+model=(base|tiny)\s+WER=([0-9.]+)")
    for model in ("base", "tiny"):
        text = (RESULTS / f"annotated1200_{model}_metrics.txt").read_text(encoding="utf-8")
        for l1, found_model, value in pattern.findall(text):
            if found_model == model:
                wer[(model, l1)] = float(value) * 100
    expected = {(m, l) for m in ("base", "tiny") for l in ("Mandarin", "Korean")}
    if set(wer) != expected:
        raise ValueError(f"Could not parse all WER values: {wer}")
    return wer


def read_phone_counts():
    counts = defaultdict(lambda: {"sub": 0, "del": 0, "add": 0})
    with (RESULTS / "phone_errors.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for kind in ("sub", "del", "add"):
                counts[row["l1"]][kind] += int(row[f"n_{kind}"])
    return counts


def read_word_rates():
    text = (RESULTS / "analysis_base.txt").read_text(encoding="utf-8")
    rates = {}
    for key in ("has_phone_error", "no_phone_error", "type:del", "type:add", "type:sub"):
        match = re.search(rf"^\s*{re.escape(key)}\s+(\d+)/(\d+)\s+=\s+([0-9.]+)", text, re.M)
        if not match:
            raise ValueError(f"Could not parse {key} from analysis_base.txt")
        wrong, total, rate = int(match.group(1)), int(match.group(2)), float(match.group(3))
        rates[key] = (wrong, total, rate * 100)
    return rates


def fig_wer(wer):
    fig, ax = plt.subplots(figsize=(8, 5.2))
    x = [0, 1]
    width = 0.34
    mandarin = [wer[("tiny", "Mandarin")], wer[("base", "Mandarin")]]
    korean = [wer[("tiny", "Korean")], wer[("base", "Korean")]]
    b1 = ax.bar([i - width / 2 for i in x], mandarin, width, label="중국어 모어 화자", color=COLORS["mandarin"])
    b2 = ax.bar([i + width / 2 for i in x], korean, width, label="한국어 모어 화자", color=COLORS["korean"])
    label_bars(ax, list(b1) + list(b2))
    ax.set_xticks(x, ["Whisper tiny", "Whisper base"])
    ax.set_ylim(0, max(mandarin + korean) * 1.22)
    ax.set_title("모어별·모델별 단어 오류율(WER)", fontsize=15, color=COLORS["dark"], pad=14)
    style_ax(ax, "WER (%)")
    ax.legend(frameon=False, fontsize=10.5)
    add_source(fig, "출처: results/annotated1200_tiny_metrics.txt, results/annotated1200_base_metrics.txt (각 600문장)")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(FIGURES / "fig1_wer_by_l1_model.png", dpi=220, facecolor="white")
    plt.close(fig)


def fig_phone_counts(counts):
    fig, ax = plt.subplots(figsize=(8, 5.2))
    x = [0, 1, 2]
    width = 0.34
    kinds = ["sub", "del", "add"]
    mandarin = [counts["Mandarin"][k] for k in kinds]
    korean = [counts["Korean"][k] for k in kinds]
    b1 = ax.bar([i - width / 2 for i in x], mandarin, width, label="중국어 모어 화자", color=COLORS["mandarin"])
    b2 = ax.bar([i + width / 2 for i in x], korean, width, label="한국어 모어 화자", color=COLORS["korean"])
    label_bars(ax, list(b1) + list(b2), fmt="{:.0f}", offset=max(mandarin + korean) * 0.018)
    ax.set_xticks(x, ["대체(substitution)", "삭제(deletion)", "첨가(addition)"])
    ax.set_ylim(0, max(mandarin + korean) * 1.18)
    ax.set_title("수동 주석 발음 오류 유형별 개수", fontsize=15, color=COLORS["dark"], pad=14)
    style_ax(ax, "오류 개수")
    ax.legend(frameon=False, fontsize=10.5)
    add_source(fig, "출처: results/phone_errors.csv (모어별 600문장, 화자 4명씩)")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(FIGURES / "fig2_phone_error_counts.png", dpi=220, facecolor="white")
    plt.close(fig)


def fig_word_rates(rates):
    labels = ["발음 오류\n없음", "발음 오류\n있음", "대체", "첨가", "삭제"]
    keys = ["no_phone_error", "has_phone_error", "type:sub", "type:add", "type:del"]
    values = [rates[k][2] for k in keys]
    colors = [COLORS["neutral"], COLORS["mandarin"], COLORS["sub"], COLORS["add"], COLORS["del"]]
    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    bars = ax.bar(labels, values, width=0.58, color=colors)
    for bar, key in zip(bars, keys):
        wrong, total, rate = rates[key]
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            rate + 0.65,
            f"{rate:.2f}%\n({wrong:,}/{total:,})",
            ha="center",
            va="bottom",
            fontsize=10.5,
            color=COLORS["dark"],
        )
    ax.axvline(1.5, color="#D5D9DC", linewidth=1)
    ax.set_ylim(0, max(values) * 1.28)
    ax.set_title("발음 오류가 있는 단어의 ASR 오인식률 (Whisper base)", fontsize=15, color=COLORS["dark"], pad=14)
    style_ax(ax, "단어 오인식률 (%)")
    add_source(
        fig,
        "출처: results/analysis_base.txt. 유형별 집단은 겹칠 수 있음(한 단어에 여러 오류 유형 가능).",
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(FIGURES / "fig3_word_error_rates.png", dpi=220, facecolor="white")
    plt.close(fig)


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    wer = read_wer()
    counts = read_phone_counts()
    rates = read_word_rates()
    print("WER (%):", wer)
    print("Phone-error counts:", dict(counts))
    print("Word rates:", rates)
    fig_wer(wer)
    fig_phone_counts(counts)
    fig_word_rates(rates)
    print(f"Wrote 3 figures to {FIGURES}")


if __name__ == "__main__":
    main()
