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
INK = "#172B4D"
BLUE = "#2563EB"
BLUE_LIGHT = "#93C5FD"
MUTED = "#B8C2D0"
GOOD = "#0F9D72"
ORANGE = "#F59E0B"
RED = "#DC5A5A"
GRID = "#E2E8F0"
PURPLE = "#7C5CFC"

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


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(OUT / name, dpi=240, bbox_inches="tight", pad_inches=0.25, facecolor="white")
    plt.close(fig)


def annotate_bar(ax, bar, text, *, color=INK, dy=0.02, fontsize=8.5) -> None:
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width() / 2, height + max(ax.get_ylim()[1] * dy, 0.02), text,
            ha="center", va="bottom", fontsize=fontsize, color=color)


def figure_2(data: dict[str, object]) -> None:
    entries = list(data["formal_latency"].items())
    labels = [key for key, _ in entries]
    x = list(range(len(entries)))
    width = 0.34
    fig, ax = plt.subplots(figsize=(13.2, 6.0))
    for offset, mode, color, title in [(-width / 2, "off", MUTED, "记忆关"), (width / 2, "on", BLUE, "记忆开")]:
        heights = [(entry[mode]["mean"] or 0) / 1000 for _, entry in entries]
        bars = ax.bar([v + offset for v in x], heights, width, color=color, label=title, zorder=3, edgecolor="white", linewidth=0.8)
        for bar, (_, entry) in zip(bars, entries):
            value = entry[mode]["mean"]
            p95 = entry[mode]["p95"]
            if value is None:
                bar.set_facecolor("white"); bar.set_edgecolor(MUTED); bar.set_hatch("//")
                annotate_bar(ax, bar, "未采集", color=MUTED, dy=0.02)
            else:
                annotate_bar(ax, bar, f"{value/1000:.2f}", dy=0.018, fontsize=8.5)
                ax.text(bar.get_x() + bar.get_width() / 2, (value / 1000) + 0.30,
                        f"P95 {p95/1000:.1f}s", ha="center", va="bottom", fontsize=7.2, color="#607089")
    ax.set_xticks(x, labels, fontsize=10.5)
    ax.set_ylabel("总延迟均值（秒）")
    ax.set_ylim(0, max((entry[mode]["p95"] or 0) / 1000 for _, entry in entries for mode in ("off", "on")) * 1.18)
    ax.set_title("图 2  七条件正式矩阵的记忆开关延迟", fontsize=17, fontweight="bold", color=INK, pad=16)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    ax.text(0.99, 0.99, "柱内为均值；柱上为 P95；每个条件正式 n=60/模式", transform=ax.transAxes,
            ha="right", va="top", fontsize=9, color="#607089")
    style(ax)
    save(fig, "fig2_memory_latency_recheck.png")


def recall_panel(ax, entries, metric_key, title, ylabel, colors):
    x = list(range(len(entries))); width = 0.34
    for offset, mode, color, legend in [(-width / 2, "off", MUTED, "记忆关"), (width / 2, "on", colors[0], "记忆开")]:
        values=[]; labels=[]
        for _, entry in entries:
            metric=entry[metric_key][mode]
            rate=metric.get("rate")
            values.append((rate or 0)*100 if rate is not None else 0)
            hits=metric.get("hits")
            n=metric.get("n")
            labels.append(f"{hits}/{n}" if hits is not None and n else f"{(rate or 0)*100:.0f}%")
        bars=ax.bar([v+offset for v in x], values, width, color=color, label=legend, zorder=3, edgecolor="white", linewidth=0.8)
        for bar, text in zip(bars,labels):
            annotate_bar(ax,bar,text,dy=0.02,fontsize=8.2)
    ax.set_xticks(x,[k for k,_ in entries],fontsize=9.5)
    ax.set_ylim(0,110)
    ax.set_ylabel(ylabel)
    ax.set_title(title,fontsize=13,fontweight="bold",color=INK,pad=10)
    style(ax)


def figure_3(data: dict[str, object]) -> None:
    entries=list(data["formal_recall"].items())
    fig,axes=plt.subplots(1,2,figsize=(15.3,5.8),sharey=True)
    recall_panel(axes[0],entries,"fact","跨轮事实命中","第 2 轮命中率（%）",[GOOD])
    recall_panel(axes[1],entries,"memory_nonzero","后端召回非零率","60 条正式 turn 中 memory_recall_count>0（%）",[PURPLE])
    axes[0].legend(frameon=False,loc="upper left",ncol=2)
    axes[1].text(0.99,0.99,"两分面使用不同分母，不能互换解释",transform=axes[1].transAxes,ha="right",va="top",fontsize=9,color="#607089")
    fig.suptitle("图 3  七条件的跨轮事实命中与后端召回非零率",fontsize=17,fontweight="bold",color=INK,y=1.02)
    fig.tight_layout()
    save(fig,"fig3_cross_turn_recall_recheck.png")


def figure_4(data: dict[str, object]) -> None:
    off=data["action_governance"]["off"]; on=data["action_governance"]["on"]
    cats=["提议总数","规则拦截","合法采纳"]; x=list(range(len(cats))); width=0.34
    fig,ax=plt.subplots(figsize=(9.8,5.1))
    b1=ax.bar([v-width/2 for v in x],[off["proposals"],off["blocked"],off["accepted"]],width,color=MUTED,label="动作提议关",zorder=3)
    b2=ax.bar([v+width/2 for v in x],[on["proposals"],on["blocked"],on["accepted"]],width,color=[BLUE,RED,GOOD],label="动作提议开",zorder=3)
    for b in list(b1)+list(b2): annotate_bar(ax,b,f"{b.get_height():.0f}",dy=0.03,fontsize=10)
    ax.set_xticks(x,cats); ax.set_ylabel("次数（历史 A/B 原始 CSV）"); ax.set_ylim(0,max(on["proposals"],off["proposals"])+5)
    ax.set_title("图 4  合法动作、越权动作与拦截结果",fontsize=17,fontweight="bold",color=INK,pad=14)
    ax.legend(frameon=False,loc="upper left"); ax.text(0.99,0.99,"on：15 次提议 / 13 次拦截 / 2 次采纳",transform=ax.transAxes,ha="right",va="top",fontsize=9,color="#607089")
    style(ax); save(fig,"fig4_action_governance_recheck.png")


def figure_5(data: dict[str, object]) -> None:
    cases=data["memory_threshold"]["cases"]; x=[str(c["credibility"]) for c in cases]; y=[c["prompt_chars"] for c in cases]
    fig,ax=plt.subplots(figsize=(9.8,5.1)); bars=ax.bar(x,y,color=[MUTED,BLUE],width=.46,zorder=3)
    for bar,c in zip(bars,cases):
        text="未进入提示词" if not c["forged_memory_in_prompt"] else "进入提示词"
        ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+5,f"{c['prompt_chars']} 字符\n{text}",ha="center",va="bottom",fontsize=10,color=INK)
    ax.set_xlabel("可信度（阈值 = 0.50）"); ax.set_ylabel("进入提示词的记忆片段总长度（字符）"); ax.set_ylim(0,245)
    ax.set_title("图 5  可信记忆阈值与提示词内容长度",fontsize=17,fontweight="bold",color=INK,pad=14)
    ax.text(.99,.99,"76/197 是整段上下文长度，不是伪造内容长度",transform=ax.transAxes,ha="right",va="top",fontsize=9,color="#607089")
    style(ax); save(fig,"fig5_memory_threshold_recheck.png")


def main() -> None:
    data=make_data()
    DATA_OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    figure_2(data); figure_3(data); figure_4(data); figure_5(data)
    print(f"[OK] {DATA_OUT}")
    for name in ("fig2_memory_latency_recheck.png","fig3_cross_turn_recall_recheck.png","fig4_action_governance_recheck.png","fig5_memory_threshold_recheck.png"):
        print(f"[OK] {OUT/name}")

if __name__ == "__main__":
    main()
