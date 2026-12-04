"""Assemble the 2026-12-05 CyberTown submission package.

The top level follows the supplied reference package with one additional
video file for direct submission review: one editable-source directory and
six files. Runtime caches, render checks,
secrets, and temporary logs stay outside the archive.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import zipfile
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt


REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent
OUT = ROOT / "结课报告" / "赛博小镇_结课报告提交材料_最终版_20261205"
EDIT = OUT / "可编辑源文件"
SOURCE_REPO = EDIT / "cybertown-eval"
FIGURES = EDIT / "图表源文件"
DATA = EDIT / "实验记录"
CODE = EDIT / "代码"
PAPERS = EDIT / "参考文献PDF"
VIDEO = EDIT / "视频"


def copy_file(source: Path, target: Path) -> None:
    if not source.exists():
        raise FileNotFoundError(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def replace_paragraph(paragraph, text: str) -> None:
    for run in list(paragraph.runs):
        paragraph._p.remove(run._r)
    paragraph.add_run(text)


def build_declaration(target: Path) -> None:
    template = ROOT / "结课报告" / "晨曦镇_结课报告提交材料" / "29_陈志远_声明表.docx"
    doc = Document(str(template))
    replace_paragraph(doc.paragraphs[1], "姓名：陈志远　学号：S202688029")
    replace_paragraph(doc.paragraphs[2], "报告题目：赛博小镇：多智能体叙事系统的可治理性设计")
    replace_paragraph(doc.paragraphs[4], "AI 生成内容占全文比例（估计）：14%")
    replace_paragraph(
        doc.paragraphs[5],
        "使用 AI 生成图表：□ 否　☑ 是（辅助构图、版式草图和图表脚本，数据由原始 CSV/JSON 计算）",
    )
    replace_paragraph(
        doc.paragraphs[6],
        "开源档位自评：□ 复现级　□ 工具级　☑ 系统级　□ 不适用",
    )
    replace_paragraph(
        doc.paragraphs[7],
        "诚信声明：本报告的分析、结论与对策由本人完成，实验数据、引用和部署记录可追溯；AI 工具仅作辅助，最终内容由本人核验并承担提交责任。",
    )

    signature = REPO / "docs" / "images" / "signature_handwritten.png"
    signature_paragraph = doc.paragraphs[8]
    for run in list(signature_paragraph.runs):
        signature_paragraph._p.remove(run._r)
    signature_paragraph.add_run("签名：")
    if signature.exists():
        signature_paragraph.add_run().add_picture(str(signature), width=Inches(1.35))
    else:
        signature_paragraph.add_run("____________________")
    signature_paragraph.paragraph_format.space_before = Pt(0)
    signature_paragraph.paragraph_format.space_after = Pt(0)
    signature_paragraph.add_run("　日期：2026-12-05")

    table = doc.tables[0]
    table.cell(1, 5).text = "核对原文、仓库文档、引用与 PDF"
    table.cell(2, 5).text = "运行 158 项测试、接口检查和中文/英文记忆检索"
    table.cell(3, 5).text = "逐图核对数据脚本、CSV 与正文"
    table.cell(4, 5).text = "逐页检查 PDF/DOCX、字体、图表与文本层"
    table.cell(5, 5).text = "核对 Git 状态、七条件矩阵、治理回放和文件清单"
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.0
                for run in paragraph.runs:
                    run.font.size = Pt(9)
    doc.sections[0].bottom_margin = Inches(0.58)

    target.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(target))


EXCLUDE_DIR_NAMES = {
    ".git",
    ".venv",
    ".pytest_cache",
    "__pycache__",
    "tmp_lo_profile",
    "memory_backup",
    "memory_backup_before_experiment",
}


def exclude_path(path: Path) -> bool:
    relative = path.relative_to(REPO)
    parts = set(relative.parts)
    if parts & EXCLUDE_DIR_NAMES:
        return True
    text = relative.as_posix()
    if text.startswith("docs/render_check"):
        return True
    if text.startswith("docs/archive_legacy"):
        return True
    if text.startswith("docs/video/contact_sheet"):
        return True
    if text.startswith("docs/images") or text.startswith("docs/video"):
        return True
    if text.startswith("references/papers"):
        return True
    if text.startswith("results"):
        return True
    if text.startswith("backend/logs") or text.startswith("backend/memory_data"):
        return True
    if text.startswith("godot/.godot") or text.startswith("godot_original/.godot"):
        return True
    if text.startswith("experiments/aup_qwen_20261203_artifacts/logs"):
        return True
    if text.startswith("experiments/aup_qwen_20261203_artifacts/session"):
        return True
    if text.startswith("docs/images/stage2_"):
        return True
    if text == "district_scene_assets_preview.png":
        return True
    if text in {
        "backend/local_demo.pid",
        "backend/local_demo_stdout.log",
        "backend/local_demo_stderr.log",
        "docs/report_text.txt",
    }:
        return True
    if path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
        return True
    if path.name in {".env", ".env.local"}:
        return True
    return False


def copy_repository() -> None:
    for source in REPO.rglob("*"):
        if source.is_dir() or exclude_path(source):
            continue
        target = SOURCE_REPO / source.relative_to(REPO)
        copy_file(source, target)


def write_source_readme() -> None:
    text = """# 赛博小镇：多智能体叙事系统的可治理性设计

本源文件包对应 2026-12-05 最终交付目录，包含完整仓库、报告源稿、七条件实验原始数据、图表、六张 Godot 运行截图、参考文献 PDF、AI 使用声明、视频和复现脚本。

## 顶层材料

- `S202688029_陈志远_实践.pdf` 是正式结课报告。
- `S202688029_陈志远_实践.docx` 是与 PDF 对应的可编辑报告。
- `S202688029_陈志远_声明表.docx` 是按课程模板填写的可编辑声明表。
- `赛博小镇_README.pdf` 是提交说明 PDF。
- `仓库与视频链接.txt` 记录 GitHub、视频和源文件入口。
- `赛博小镇_部署与运行演示_最终版_20261205.mp4` 是可直接播放的部署演示视频。
- `可编辑源文件.zip` 是本目录的源文件归档。

## 最新证据口径

- 七个正式条件覆盖本地 Qwen2.5-1.5B、本地 DeepSeek API、H100 Qwen3-8B、H100 Qwen2.5-1.5B、H100 DeepSeek API、AUP Qwen2.5-1.5B 和 AUP DeepSeek API。
- 每个条件采用 2 次预热、10 次正式重复、每次 6 轮，记忆开关各保留 60 条正式逐轮记录，共 840 条正式记录，request failure 为 0，重复组合键为 0。
- 后端召回非零率按正式 60 条逐轮记录中 `memory_recall_count > 0` 的比例计算。AUP Qwen 记忆开组为 50%，本地 Qwen2.5-1.5B 为 20%，本地 DeepSeek API 为 16.67%，其余正式条件为 0%。
- 首 token 延迟、吞吐、NPC 文字质量盲评和外部独立用户复现未进入本轮统计，报告保留了对应的证据边界。

## 安全与复现

仓库与归档不包含 API key、SSH 私钥、模型权重、个人对话日志或运行时缓存。请先阅读 `cybertown-eval/docs/AUP_NEW_ACCOUNT_RUNBOOK_20261203.md`、`cybertown-eval/docs/H100_SSH_CONNECTION.md` 和 `cybertown-eval/HANDOVER.md`，再按本地、H100 或 AUP 的复现入口运行。
"""
    (EDIT / "README.md").write_text(text, encoding="utf-8")


def copy_curated_source_files() -> None:
    copy_file(REPO / "docs" / "PRACTICE_B_REPORT_V2.md", EDIT / "赛博小镇_实践报告源稿.md")
    copy_file(REPO / "docs" / "PRACTICE_B_REPORT_V2.docx", EDIT / "S202688029_陈志远_实践_可编辑.docx")
    copy_file(REPO / "docs" / "AI_USAGE_STATEMENT.docx", EDIT / "AI_USAGE_STATEMENT.docx")
    copy_file(REPO / "docs" / "AI_USAGE_STATEMENT.pdf", EDIT / "AI_USAGE_STATEMENT.pdf")
    copy_file(REPO / "docs" / "README_SUBMISSION.docx", EDIT / "README_SUBMISSION.docx")
    copy_file(REPO / "docs" / "README_SUBMISSION.pdf", EDIT / "README_SUBMISSION.pdf")
    copy_file(REPO / "HANDOVER.md", EDIT / "HANDOVER.md")
    (EDIT / "签名位说明.txt").write_text("声明表已嵌入用户提供的手写签名图，日期填写为 2026-12-05。\n", encoding="utf-8")

    figure_names = [
        "fig0_governance_loop_generated.png",
        "fig2_memory_latency_recheck.png",
        "fig3_cross_turn_recall_recheck.png",
        "fig4_action_governance_recheck.png",
        "fig5_memory_threshold_recheck.png",
        "center_main_town_overview.png",
        "fig7_four_districts.png",
        "signature_handwritten.png",
        "district_relations_square.png",
        "district_memory_archive.png",
        "district_evidence_replay.png",
        "district_silent_garden.png",
    ]
    for name in figure_names:
        copy_file(REPO / "docs" / "images" / name, FIGURES / name)
    for screenshot in (REPO / "docs" / "images" / "final_game_screenshots").glob("*.png"):
        copy_file(screenshot, FIGURES / "final_game_screenshots" / screenshot.name)
    for screenshot in (REPO / "docs" / "images" / "final_game_screenshots_report").glob("*.jpg"):
        copy_file(screenshot, FIGURES / "final_game_screenshots_report" / screenshot.name)
    copy_file(
        REPO / "docs" / "images" / "final_game_screenshots_contact_sheet.jpg",
        FIGURES / "final_game_screenshots_contact_sheet.jpg",
    )

    data_names = [
        "experiment_manifest_20261204.json",
        "figure_data_recheck_20261204.json",
        "aup_qwen_formal_20261203_183304.csv",
        "aup_qwen_formal_20261203_183304_raw.json",
        "aup_qwen_formal_20261203_183304_summary.json",
        "aup_qwen_formal_20261203_183304.sha256",
        "aup_deepseek_20261203.csv",
        "aup_deepseek_20261203_raw.json",
        "aup_deepseek_20261203_summary.json",
        "matrix_local_qwen15b_formal_20261202.csv",
        "matrix_local_qwen15b_formal_20261202_raw.json",
        "matrix_local_qwen15b_formal_20261202_summary.json",
        "matrix_local_deepseek_formal_20261202.csv",
        "matrix_local_deepseek_formal_20261202_raw.json",
        "matrix_local_deepseek_formal_20261202_summary.json",
        "AB_RESULTS.md",
        "ab_action_off.csv",
        "ab_action_on_a.csv",
        "ab_action_on_b.csv",
        "governance/memory_ledger_check.txt",
        "governance/recovery_consistency_after_memory_fix_final.json",
    ]
    for name in data_names:
        copy_file(REPO / "experiments" / name, DATA / name)
    for source in (REPO / "experiments" / "h100_20261202").glob("*"):
        if source.is_file():
            copy_file(source, DATA / "h100_20261202" / source.name)
    for relative in [
        "tools/build_practice_b_report_v2.py",
        "tools/build_readme_pdf.py",
        "tools/make_figures_recheck.py",
        "tools/assemble_submission_20261204.py",
        "tools/assemble_submission_20261205.py",
        "tools/enhance_demo_video_20261205.py",
        "tools/run_consistency_audit.py",
        "tools/summarize_aup_formal_matrix.py",
        "tools/aup_session.sh",
        "tests/test_working_memory_retrieval.py",
    ]:
        copy_file(REPO / relative, CODE / Path(relative).name)
    for paper in (REPO / "references" / "papers").glob("*.pdf"):
        copy_file(paper, PAPERS / paper.name)


def write_links() -> None:
    video = REPO / "docs" / "video" / "赛博小镇_部署与运行演示_最终版_20261205.mp4"
    digest = hashlib.sha256(video.read_bytes()).hexdigest()
    text = f"""赛博小镇结课提交材料
更新日期：2026-12-05

GitHub 仓库：https://github.com/lingqinwd/cybertown-eval
视频仓库路径：https://github.com/lingqinwd/cybertown-eval/blob/main/docs/video/赛博小镇_部署与运行演示_最终版_20261205.mp4
本地视频路径：{video}
本地源文件目录：{EDIT}
本地源文件归档：{OUT / '可编辑源文件.zip'}
视频 SHA-256：{digest}

视频说明：本地 Godot 4.5.2 客户端与 FastAPI 后端的部署运行演示，提交版为 1920×1080、60 fps、178.69 秒，按 AUP 浏览器、PowerShell 代理和 Godot 游戏三个页面展示真实联调，并在每个时间段标注操作、目的和验收内容。
"""
    (OUT / "仓库与视频链接.txt").write_text(text, encoding="utf-8")


def write_source_zip() -> None:
    archive = OUT / "可编辑源文件.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for source in EDIT.rglob("*"):
            if source.is_file():
                relative = source.relative_to(EDIT)
                text = relative.as_posix()
                if (
                    text.startswith("视频/")
                    or text.startswith("cybertown-eval/tmp/")
                    or text.startswith("cybertown-eval/results/")
                    or text.startswith("cybertown-eval/docs/render_check/")
                    or text.startswith("cybertown-eval/prototype_minimal/assets/fonts/")
                    or text in {
                        "cybertown-eval/cybertown-eval-practice-b-source.zip",
                        "cybertown-eval/cybertown-godot-web.zip",
                        "cybertown-eval/docs/PRACTICE_B_REPORT_V2.md",
                        "cybertown-eval/docs/PRACTICE_B_REPORT_V2.docx",
                        "cybertown-eval/docs/PRACTICE_B_REPORT_V2.pdf",
                        "cybertown-eval/docs/README_SUBMISSION.docx",
                        "cybertown-eval/docs/README_SUBMISSION.pdf",
                        "cybertown-eval/docs/AI_USAGE_STATEMENT.docx",
                        "cybertown-eval/docs/AI_USAGE_STATEMENT.pdf",
                    }
                ):
                    continue
                zf.write(source, text)
    print(f"[OK] {archive} {archive.stat().st_size}")


def main() -> None:
    for directory in (OUT, EDIT, SOURCE_REPO, FIGURES, DATA, CODE, PAPERS, VIDEO):
        directory.mkdir(parents=True, exist_ok=True)
    build_declaration(OUT / "S202688029_陈志远_声明表.docx")
    build_declaration(EDIT / "S202688029_陈志远_声明表_可编辑.docx")
    copy_file(REPO / "docs" / "PRACTICE_B_REPORT_V2.pdf", OUT / "S202688029_陈志远_实践.pdf")
    copy_file(REPO / "docs" / "PRACTICE_B_REPORT_V2.docx", OUT / "S202688029_陈志远_实践.docx")
    copy_file(REPO / "docs" / "README_SUBMISSION.pdf", OUT / "赛博小镇_README.pdf")
    copy_file(REPO / "docs" / "video" / "赛博小镇_部署与运行演示_最终版_20261205.mp4", OUT / "赛博小镇_部署与运行演示_最终版_20261205.mp4")
    copy_repository()
    copy_curated_source_files()
    copy_file(REPO / "docs" / "video" / "赛博小镇_部署与运行演示_最终版_20261205.mp4", VIDEO / "赛博小镇_部署与运行演示_最终版_20261205.mp4")
    (VIDEO / "视频说明.txt").write_text("本地部署运行演示，提交版 1920×1080、60 fps，时长 178.69 秒，包含 AUP 浏览器、PowerShell 代理和 Godot 游戏三个阶段。\n", encoding="utf-8")
    write_source_readme()
    write_links()
    write_source_zip()
    print(f"[OK] {OUT}")


if __name__ == "__main__":
    main()
