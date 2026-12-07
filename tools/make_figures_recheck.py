"""Generate the current seven-condition experiment figures.

The formal comparison is read from experiments/experiment_manifest_20261204.json.
Historical action-governance and memory-threshold experiments remain separate
because they answer different questions. Every plotted value is copied from a
preserved CSV/summary file or is computed from that file with the stated
sample denominator.
"""
from __future__ import annotations

import csv
import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
EXPERIMENTS = REPO / "experiments"
OUT = REPO / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
DATA_OUT = EXPERIMENTS / "figure_data_recheck_20261204.json"


def font_setup() -> None:
    candidates = [
        Path.home() / "AppData/Local/Microsoft/Windows/Fonts/AlibabaPuHuiTi-3-65-Medium.ttf",
        Path(r"C:\Windows\Fonts\AlibabaPuHuiTi-3-65-Medium.ttf"),
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\msyh.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            try:
                font_manager.fontManager.addfont(str(candidate))
            except Exception:
                pass
            break
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Alibaba PuHuiTi 3.0", "Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


font_setup()
INK = "#1F2937"
BLUE = "#4C78A8"
BLUE_LIGHT = "#A9C4D8"
MUTED = "#C8D3DE"
GOOD = "#5A9C94"
ORANGE = "#E3A15B"
RED = "#C96B67"
GRID = "#D7DEE7"
PURPLE = "#8B73AD"
PANEL = "#F5F8FB"

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": GRID,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def figure_0() -> None:
    """Draw a compact governance architecture with the paper-like flow style."""
    fig, ax = plt.subplots(figsize=(12.2, 6.0))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_facecolor("white")

    boxes = [
        (0.5, 3.85, 2.2, 1.15, "玩家输入", "对话、位置与操作", "#E9F1F7", BLUE),
        (3.1, 3.85, 2.2, 1.15, "内容生成", "回复与候选动作", "#EEF4F7", BLUE),
        (5.7, 3.85, 2.2, 1.15, "规则校验", "白名单、位置、前置条件", "#FFF3E4", ORANGE),
        (8.3, 3.85, 2.2, 1.15, "状态更新", "金币、物品、任务与位置", "#EAF4F2", GOOD),
        (3.1, 1.30, 2.2, 1.15, "记忆与关系", "召回、纠正和关系事件", "#F0ECF7", PURPLE),
        (5.7, 1.30, 2.2, 1.15, "证据记录", "事件摘要与链式校验", "#F1F4F7", BLUE),
        (8.3, 1.30, 2.2, 1.15, "治理回放", "跨环境比较规则结果", "#FFF3E4", ORANGE),
    ]
    for x, y, w, h, title, detail, face, edge in boxes:
        patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08",
                               linewidth=1.25, edgecolor=edge, facecolor=face)
        ax.add_patch(patch)
        ax.text(x + w / 2, y + 0.72, title, ha="center", va="center",
                fontsize=12, color=INK, fontweight="normal")
        ax.text(x + w / 2, y + 0.34, detail, ha="center", va="center",
                fontsize=8.7, color=INK)

    arrows = [
        ((2.7, 4.43), (3.0, 4.43)),
        ((5.3, 4.43), (5.6, 4.43)),
        ((7.9, 4.43), (8.2, 4.43)),
        ((9.4, 3.80), (9.4, 2.62)),
        ((8.2, 1.88), (7.9, 1.88)),
        ((5.6, 1.88), (5.3, 1.88)),
        ((4.2, 2.55), (4.2, 3.78)),
        ((7.0, 2.55), (7.0, 3.78)),
    ]
    for start, end in arrows:
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=14,
                                     linewidth=1.5, color=BLUE))

    # Section labels are explanatory text and remain black. The box outlines
    # and fills carry the visual grouping, so colour is reserved for the
    # architecture's semantic layers rather than for headings.
    ax.text(1.25, 5.52, "输入层", ha="center", va="center", fontsize=10, color=INK)
    ax.text(6.8, 5.52, "生成与裁决层", ha="center", va="center", fontsize=10, color=INK)
    ax.text(6.8, 0.64, "证据与复现层", ha="center", va="center", fontsize=10, color=INK)
    ax.text(9.4, 5.52, "同一规则，三种运行环境", ha="center", va="center", fontsize=9.5, color=INK)
    fig.savefig(OUT / "fig0_governance_loop_generated.png", dpi=240, bbox_inches="tight", pad_inches=0.25, facecolor="white")
    plt.close(fig)


def read_csv(name: str) -> list[dict[str, str]]:
    with (EXPERIMENTS / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def number(value: object) -> float | None:
    try:
        if value in (None, "", "None"):
            return None
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def stats(values: list[float]) -> dict[str, float | int | None]:
    return {
        "n": len(values),
        "mean": round(statistics.mean(values), 3) if values else None,
        "median": round(statistics.median(values), 3) if values else None,
        "p95": round(percentile(values, 0.95), 3) if values else None,
    }


def latency_stats(rows: list[dict[str, str]], field: str) -> dict[str, float | int | None]:
    return stats([v for row in rows if (v := number(row.get(field))) is not None])


def second_turn_recall(rows: list[dict[str, str]], field: str) -> dict[str, object]:
    # The fixed script asks a fact question on turn 2. The legacy A/B files
    # also expose turn 4 and 6, so retain those only for legacy provenance.
    second = [row for row in rows if str(row.get("turn", "")) == "2"]
    values = [number(row.get(field)) for row in second]
    usable = [v for v in values if v is not None]
    hits = sum(v > 0 for v in usable)
    return {"hits": hits, "n": len(usable), "rate": round(hits / len(usable), 4) if usable else None}


def action_counts(rows: list[dict[str, str]]) -> dict[str, int]:
    proposal_count = blocked_count = accepted_count = 0
    for row in rows:
        for token in (row.get("codes") or "").split(";"):
            if not token:
                continue
            code, _, multiplicity = token.partition("×")
            count = int(multiplicity or 1)
            proposal_count += count
            if code == "ok":
                accepted_count += count
            else:
                blocked_count += count
    return {"proposals": proposal_count, "blocked": blocked_count, "accepted": accepted_count}


def label_for(condition_id: str) -> str:
    return {
        "local_qwen15b": "本地\nQwen 1.5B",
        "local_deepseek": "本地\nDeepSeek",
        "h100_qwen3_8b": "H100\nQwen3 8B",
        "h100_deepseek": "H100\nDeepSeek",
        "h100_qwen25_15b": "H100\nQwen 1.5B",
        "aup_qwen25_15b": "AUP\nQwen 1.5B",
        "aup_deepseek": "AUP\nDeepSeek",
    }.get(condition_id, condition_id)


def normalized_latency(stats_value: dict[str, object]) -> dict[str, object]:
    value = stats_value.get("latency_ms") or stats_value.get("total_latency_ms") or {}
    return {"n": value.get("n"), "mean": value.get("mean"), "median": value.get("median"), "p95": value.get("p95")}


def make_data() -> dict[str, object]:
    manifest = json.loads((EXPERIMENTS / "experiment_manifest_20261204.json").read_text(encoding="utf-8"))
    action_off = read_csv("ab_action_off.csv")
    action_on = read_csv("ab_action_on_a.csv") + read_csv("ab_action_on_b.csv")
    formal_latency: dict[str, object] = {}
    formal_recall: dict[str, object] = {}
    for condition in manifest["conditions"]:
        cid = condition["id"]
        label = label_for(cid)
        formal_latency[label] = {
            "id": cid,
            "hardware": condition["hardware"],
            "model": condition["model"],
            "off": normalized_latency(condition["conditions"]["off"]["stats"]),
            "on": normalized_latency(condition["conditions"]["on"]["stats"]),
            "source": [condition["conditions"]["off"]["csv"], condition["conditions"]["on"]["csv"]],
        }
        formal_recall[label] = {
            "id": cid,
            "fact": {
                "off": condition["conditions"]["off"]["stats"].get("turn2_fact_recall", {}),
                "on": condition["conditions"]["on"]["stats"].get("turn2_fact_recall", {}),
            },
            "memory_nonzero": {
                "off": {"rate": condition["conditions"]["off"]["stats"].get("memory_recall_nonzero_rate"), "hits": None, "n": 60},
                "on": {"rate": condition["conditions"]["on"]["stats"].get("memory_recall_nonzero_rate"), "hits": None, "n": 60},
            },
            "metric": "固定脚本第 2 轮事实命中与 60 条正式 turn 的 memory_recall_count>0 比例",
        }
    return {
        "schema": "cybertown-figure-data/v2",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "manifest": "experiments/experiment_manifest_20261204.json",
        "formal_condition_count": len(formal_latency),
        "formal_latency": formal_latency,
        "formal_recall": formal_recall,
        "action_governance": {
            "off": action_counts(action_off),
            "on": action_counts(action_on),
            "source": ["experiments/ab_action_off.csv", "experiments/ab_action_on_a.csv", "experiments/ab_action_on_b.csv"],
            "note": "历史 A/B 机制实验，on 记录 15 次提议、13 次拦截和 2 次合法采纳。",
        },
        "memory_threshold": {
            "threshold": 0.5,
            "cases": [
                {"credibility": 0.2, "prompt_chars": 76, "forged_memory_in_prompt": False},
                {"credibility": 0.9, "prompt_chars": 197, "forged_memory_in_prompt": True},
            ],
            "source": ["experiments/AB_RESULTS.md", "experiments/governance/memory_ledger_check.txt"],
            "note": "76/197 为进入提示词的记忆片段总长度。",
        },
        "missing_metrics": [
            "首 token 延迟：非流式 runner 没有时间戳，保留为 unavailable。",
            "吞吐：原始记录没有 token 数，保留为 unavailable。",
            "文本事实命中与后端 memory_recall_nonzero_rate 是不同指标，图 3 分面展示。",
        ],
    }


def style(ax, grid_axis="y") -> None:
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis=grid_axis, color=GRID, linestyle="--", linewidth=0.8, alpha=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def save(fig: plt.Figure, name: str, *, dpi: int = 240) -> None:
    fig.savefig(OUT / name, dpi=dpi, bbox_inches="tight", pad_inches=0.25, facecolor="white")
    plt.close(fig)


def annotate_bar(ax, bar, text, *, color=INK, dy=0.02, fontsize=8.5) -> None:
    height = bar.get_height()
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        height + max(ax.get_ylim()[1] * dy, 0.02),
        text,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color=color,
    )


def figure_2(data: dict[str, object]) -> None:
    entries = list(data["formal_latency"].items())
    labels = [key for key, _ in entries]
    x = list(range(len(entries)))
    width = 0.34
    fig, ax = plt.subplots(figsize=(12.6, 5.5))
    for offset, mode, color, title in [
        (-width / 2, "off", BLUE_LIGHT, "记忆关"),
        (width / 2, "on", BLUE, "记忆开"),
    ]:
        heights = [(entry[mode]["mean"] or 0) / 1000 for _, entry in entries]
        bars = ax.bar(
            [v + offset for v in x],
            heights,
            width,
            color=color,
            label=title,
            zorder=3,
            edgecolor="white",
            linewidth=0.8,
        )
        for bar, (_, entry) in zip(bars, entries):
            value = entry[mode]["mean"]
            if value is None:
                bar.set_facecolor("white")
                bar.set_edgecolor(MUTED)
                bar.set_hatch("//")
                annotate_bar(ax, bar, "未采集", color=INK, dy=0.02)
            else:
                annotate_bar(ax, bar, f"{value / 1000:.2f}", color=INK, dy=0.018, fontsize=8.5)
    ax.set_xticks(x, labels, fontsize=10.5)
    ax.set_ylabel("总延迟均值（秒）", color=INK)
    ax.set_ylim(0, 10)
    ax.legend(frameon=False, loc="upper left", ncol=2, handlelength=1.6)
    style(ax)
    save(fig, "fig2_memory_latency_recheck.png")


def recall_panel(ax, entries, metric_key, title, ylabel, colors):
    x = list(range(len(entries)))
    width = 0.34
    for offset, mode, color, legend in [
        (-width / 2, "off", BLUE_LIGHT, "记忆关"),
        (width / 2, "on", colors[0], "记忆开"),
    ]:
        values = []
        labels = []
        for _, entry in entries:
            metric = entry[metric_key][mode]
            rate = metric.get("rate")
            values.append((rate or 0) * 100 if rate is not None else 0)
            hits = metric.get("hits")
            n = metric.get("n")
            labels.append(f"{hits}/{n}" if hits is not None and n else f"{(rate or 0) * 100:.0f}%")
        bars = ax.bar(
            [v + offset for v in x],
            values,
            width,
            color=color,
            label=legend,
            zorder=3,
            edgecolor="white",
            linewidth=0.8,
        )
        for bar, text in zip(bars, labels):
            annotate_bar(ax, bar, text, color=INK, dy=0.02, fontsize=8.2)
    ax.set_xticks(x, [key for key, _ in entries], fontsize=9.5)
    ax.set_ylim(0, 110)
    ax.set_ylabel(ylabel, color=INK)
    ax.set_title(title, fontsize=13, fontweight="bold", color=INK, pad=16)
    style(ax)


def figure_3(data: dict[str, object]) -> None:
    entries = list(data["formal_recall"].items())
    # 上下两栏排版：在正文满宽（约 6 in）下把图高从 2 in 提到 5 in 左右，
    # 柱高、数值标注和坐标轴文字都随之放大，打印时更容易辨认。
    fig, axes = plt.subplots(2, 1, figsize=(9.0, 6.2), sharey=True)
    recall_panel(axes[0], entries, "fact", "跨轮事实命中", "命中率（%）", [GOOD])
    recall_panel(axes[1], entries, "memory_nonzero", "后端召回非零率", "非零率（%）", [PURPLE])
    for ax in axes:
        for label in ax.get_xticklabels():
            label.set_rotation(15)
            label.set_ha("right")
            label.set_fontsize(9.2)
    # Keep a single legend above both facets so it cannot collide with the
    # left facet title. The two panels use identical scales and labels.
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="upper center", ncol=2,
               bbox_to_anchor=(0.5, 0.995), fontsize=11)
    fig.subplots_adjust(top=0.885, bottom=0.145, left=0.118, right=0.985, hspace=0.62)
    save(fig, "fig3_cross_turn_recall_recheck.png", dpi=300)


def figure_4(data: dict[str, object]) -> None:
    off = data["action_governance"]["off"]
    on = data["action_governance"]["on"]
    cats = ["提议总数", "规则拦截", "合法采纳"]
    x = list(range(len(cats)))
    width = 0.32
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    b1 = ax.bar(
        [v - width / 2 for v in x],
        [off["proposals"], off["blocked"], off["accepted"]],
        width,
        color=BLUE_LIGHT,
        label="动作提议关",
        zorder=3,
    )
    b2 = ax.bar(
        [v + width / 2 for v in x],
        [on["proposals"], on["blocked"], on["accepted"]],
        width,
        color=ORANGE,
        label="动作提议开",
        zorder=3,
    )
    for bar in list(b1) + list(b2):
        annotate_bar(ax, bar, f"{bar.get_height():.0f}", color=INK, dy=0.03, fontsize=10)
    ax.set_xticks(x, cats)
    ax.set_ylabel("次数（历史 A/B 原始 CSV）", color=INK)
    ax.set_ylim(0, 16.5)
    # Keep the legend clear of the 15-count bar annotation at the top left.
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.02), ncol=2, handlelength=1.6)
    fig.subplots_adjust(top=0.84)
    style(ax)
    save(fig, "fig4_action_governance_recheck.png")


def figure_5(data: dict[str, object]) -> None:
    cases = data["memory_threshold"]["cases"]
    x = [str(c["credibility"]) for c in cases]
    y = [c["prompt_chars"] for c in cases]
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    bars = ax.bar(x, y, color=[BLUE_LIGHT, ORANGE], width=0.46, zorder=3)
    for bar, case in zip(bars, cases):
        text = "未进入提示词" if not case["forged_memory_in_prompt"] else "进入提示词"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 5,
            f"{case['prompt_chars']} 字符\n{text}",
            ha="center",
            va="bottom",
            fontsize=10,
            color=INK,
        )
    ax.axvline(0.5, color=INK, linewidth=1.2, linestyle="--", zorder=2)
    ax.set_xlabel("可信度（阈值 = 0.50）", color=INK)
    ax.set_ylabel("进入提示词的记忆片段总长度（字符）", color=INK)
    ax.set_ylim(0, 220)
    style(ax)
    save(fig, "fig5_memory_threshold_recheck.png")


def figure_7() -> None:
    """Compose the four existing full district maps without embedded labels."""
    source_dir = REPO / "godot" / "assets" / "districts"
    names = [
        "forum_room_full.png",
        "archive_room_full.png",
        "relay_room_full.png",
        "garden_room_full.png",
    ]
    images = []
    for name in names:
        image = Image.open(source_dir / name).convert("RGB")
        image.thumbnail((760, 500), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (760, 500), "white")
        x = (canvas.width - image.width) // 2
        y = (canvas.height - image.height) // 2
        canvas.paste(image, (x, y))
        images.append(canvas)
    sheet = Image.new("RGB", (1520, 1000), "white")
    sheet.paste(images[0], (0, 0))
    sheet.paste(images[1], (760, 0))
    sheet.paste(images[2], (0, 500))
    sheet.paste(images[3], (760, 500))
    sheet.save(OUT / "fig7_four_districts.png", dpi=(180, 180))


def main() -> None:
    data = make_data()
    DATA_OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    figure_2(data)
    figure_3(data)
    figure_4(data)
    figure_5(data)
    figure_7()
    print(f"[OK] {DATA_OUT}")
    for name in (
        "fig2_memory_latency_recheck.png",
        "fig3_cross_turn_recall_recheck.png",
        "fig4_action_governance_recheck.png",
        "fig5_memory_threshold_recheck.png",
        "fig7_four_districts.png",
    ):
        print(f"[OK] {OUT / name}")


if __name__ == "__main__":
    main()
