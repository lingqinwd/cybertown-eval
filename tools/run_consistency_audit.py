"""运行跨模型/算力的治理一致性回放。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from governance_replay import compare_profiles  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profiles",
        default="H100,local-workstation,cloud-api",
        help="逗号分隔的模型/硬件标签",
    )
    parser.add_argument("--actions", type=Path, help="可选的动作序列 JSON 文件")
    parser.add_argument("--output", type=Path, help="可选的结果 JSON 路径")
    args = parser.parse_args()

    actions = None
    if args.actions:
        actions = json.loads(args.actions.read_text(encoding="utf-8"))
        if isinstance(actions, dict):
            actions = actions.get("actions")
    report = compare_profiles(args.profiles.split(","), actions)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if report["governance_consistent"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
