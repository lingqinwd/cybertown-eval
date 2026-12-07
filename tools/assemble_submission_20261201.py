"""Assemble the 2026-12-01 CyberTown submission package.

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

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent
OUT = ROOT / "结课报告" / "赛博小镇_结课报告提交材料_最终版_20261201"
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


def build_declaration(target: Path) -> None:
    # Use the exact generated declaration document that is also embedded in
    # the report appendix. This keeps the root declaration, editable copy and
    # appendix on one structured source of truth.
    source = REPO / "docs" / "AI_USAGE_STATEMENT.docx"
    copy_file(source, target)


EXCLUDE_DIR_NAMES = {
    ".git",
    ".venv",
    ".pytest_cache",
    "__pycache__",
    "tmp_lo_profile",
    "tmp",
    "memory_backup",
    "memory_backup_before_experiment",
    "godot_original",
}

EXCLUDE_FILE_NAMES = {
    "HANDOVER.md",
    "assemble_submission_20261202.py",
    "assemble_submission_20261204.py",
    "assemble_submission_20261205.py",
    "enhance_demo_video_20261205.py",
}


def exclude_path(path: Path) -> bool:
    relative = path.relative_to(REPO)
    parts = set(relative.parts)
    if path.name in EXCLUDE_FILE_NAMES:
        return True
    if parts & EXCLUDE_DIR_NAMES:
        return True
    text = relative.as_posix()
    if text.startswith("docs/render_check"):
        return True
    if text.startswith("docs/archive_legacy"):
        return True
    if text in {
        "docs/PRACTICE_B_REPORT_V2.md",
        "docs/PRACTICE_B_REPORT_V2.docx",
        "docs/PRACTICE_B_REPORT_V2.pdf",
        "docs/AI_USAGE_STATEMENT.docx",
        "docs/AI_USAGE_STATEMENT.pdf",
        "docs/README_SUBMISSION.md",
        "docs/README_SUBMISSION.docx",
        "docs/README_SUBMISSION.pdf",
    }:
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
    if text.startswith("godot/assets/world/"):
        return True
    if text == "godot/assets/audio/BGM.ogg":
        return True
    if text.startswith("godot/assets/districts/") and "_room_gen" in path.name:
        return True
    if text in {
        "godot/assets/fonts/Times-New-Roman.ttf",
        "godot/assets/fonts/Times-New-Roman-Bold.ttf",
    }:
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
    # Keep the editable source byte-for-byte aligned with the README used to
    # generate the submission PDF.
    copy_file(REPO / "README.md", EDIT / "README.md")


def copy_curated_source_files() -> None:
    copy_file(REPO / "docs" / "PRACTICE_B_REPORT_V2.md", EDIT / "赛博小镇_实践报告源稿.md")
    copy_file(REPO / "docs" / "PRACTICE_B_REPORT_V2.docx", EDIT / "S202688029_陈志远_实践_可编辑.docx")

    figure_names = [
        "fig2_memory_latency_recheck.png",
        "fig3_cross_turn_recall_recheck.png",
        "fig4_action_governance_recheck.png",
        "fig5_memory_threshold_recheck.png",
        "center_main_town_overview.png",
        "fig7_four_districts.png",
        "signature_handwritten.png",
    ]
    for name in figure_names:
        copy_file(REPO / "docs" / "images" / name, FIGURES / name)
    # The report-ready JPG contact assets are sufficient for editing the
    # document. Omit the duplicate six full-resolution PNG screenshots from
    # the ZIP to keep the source archive within the course size limit.
    for screenshot in (REPO / "docs" / "images" / "final_game_screenshots_report").glob("*.jpg"):
        copy_file(screenshot, FIGURES / "final_game_screenshots_report" / screenshot.name)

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
        "tools/rebuild_references_20261205.py",
        "tools/assemble_submission_20261201.py",
        "tools/run_consistency_audit.py",
        "tools/summarize_aup_formal_matrix.py",
        "tools/aup_session.sh",
        "tests/test_working_memory_retrieval.py",
    ]:
        copy_file(REPO / relative, CODE / Path(relative).name)
    for paper in (REPO / "references" / "papers" / "final_20261205").glob("*.pdf"):
        copy_file(paper, PAPERS / paper.name)


def write_links() -> None:
    video = REPO / "docs" / "video" / "赛博小镇_部署与运行演示视频.mp4"
    digest = hashlib.sha256(video.read_bytes()).hexdigest()
    text = f"""赛博小镇结课提交材料
更新日期：2026-12-01

GitHub 仓库：https://github.com/lingqinwd/cybertown-eval
视频：https://github.com/lingqinwd/cybertown-eval/blob/main/docs/video/赛博小镇_部署与运行演示视频.mp4
本地视频：可编辑源文件\\cybertown-eval\\docs\\video\\赛博小镇_部署与运行演示视频.mp4
本地源文件：可编辑源文件
源文件归档：S202688029_陈志远_源文件.zip
视频 SHA-256：{digest}

视频说明：Godot 4.5.2 客户端与 FastAPI 后端的部署运行演示，提交版为 1920×1080、60 fps、178.69 秒，按 AUP 浏览器、PowerShell 代理和 Godot 游戏三个页面展示真实联调，并在每个时间段标注操作、目的和验收内容。
"""
    (OUT / "仓库与视频链接.txt").write_text(text, encoding="utf-8")


def write_source_zip() -> None:
    archive = OUT / "S202688029_陈志远_源文件.zip"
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
    # Rebuild the generated delivery directory from scratch so excluded legacy
    # files from an earlier run cannot survive into the new ZIP.
    if OUT.exists():
        shutil.rmtree(OUT)
    for directory in (OUT, EDIT, SOURCE_REPO, FIGURES, DATA, CODE, PAPERS, VIDEO):
        directory.mkdir(parents=True, exist_ok=True)
    build_declaration(OUT / "S202688029_陈志远_声明表.docx")
    build_declaration(EDIT / "S202688029_陈志远_声明表_可编辑.docx")
    copy_file(REPO / "docs" / "PRACTICE_B_REPORT_V2.pdf", OUT / "S202688029_陈志远_实践.pdf")
    copy_file(REPO / "docs" / "PRACTICE_B_REPORT_V2.docx", OUT / "S202688029_陈志远_实践.docx")
    copy_file(REPO / "docs" / "README_SUBMISSION.pdf", OUT / "赛博小镇_README.pdf")
    copy_file(REPO / "README.md", OUT / "README.md")
    copy_file(REPO / "docs" / "video" / "赛博小镇_部署与运行演示视频.mp4", OUT / "赛博小镇_部署与运行演示视频.mp4")
    copy_repository()
    copy_curated_source_files()
    copy_file(REPO / "docs" / "video" / "赛博小镇_部署与运行演示视频.mp4", VIDEO / "赛博小镇_部署与运行演示视频.mp4")
    (VIDEO / "视频说明.txt").write_text("本地部署运行演示，提交版 1920×1080、60 fps，时长 178.69 秒，包含 AUP 浏览器、PowerShell 代理和 Godot 游戏三个阶段。\n", encoding="utf-8")
    write_source_readme()
    write_links()
    write_source_zip()
    print(f"[OK] {OUT}")


if __name__ == "__main__":
    main()
