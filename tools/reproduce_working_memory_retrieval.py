#!/usr/bin/env python3
"""Reproduce the deterministic working-memory retrieval sample.

This probe does not start a model, Qdrant, or HTTP server.  It exercises the
same ``WorkingMemory.retrieve`` path used by the backend with a fixed set of
records so that before/after retrieval results remain auditable.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from datetime import datetime, timedelta
from pathlib import Path

from hello_agents.memory import MemoryConfig
from hello_agents.memory.base import MemoryItem
from hello_agents.memory.types import working as working_memory
from hello_agents.memory.types.working import WorkingMemory


CHINESE_QUERY = "你还记得我的名字，以及我正在做什么项目吗？"
ENGLISH_QUERY = "What is my name and project?"


def build_memory() -> WorkingMemory:
    memory = WorkingMemory(
        MemoryConfig(working_memory_capacity=20, working_memory_tokens=4000)
    )
    now = datetime.now()
    records = [
        MemoryItem(
            id="cn-player",
            content="玩家说：你好，我叫小林，我正在做一个赛博小镇课程项目。",
            memory_type="working",
            user_id="NPC-1::player-1",
            timestamp=now,
            importance=0.5,
        ),
        MemoryItem(
            id="cn-npc",
            content="我说：很高兴认识你，小林。",
            memory_type="working",
            user_id="NPC-1::player-1",
            timestamp=now,
            importance=0.6,
        ),
        MemoryItem(
            id="other-player",
            content="玩家说：我叫小林，但我在做另一个项目。",
            memory_type="working",
            user_id="NPC-1::player-2",
            timestamp=now,
            importance=0.5,
        ),
        MemoryItem(
            id="en-player",
            content="Player says: my name is Alice and I am building a cyber town course project.",
            memory_type="working",
            user_id="NPC-1::player-1",
            timestamp=now,
            importance=0.5,
        ),
    ]
    for index, record in enumerate(records):
        # hello-agents 0.2.x compares MemoryItem objects when priority and
        # timestamp tie; distinct microseconds keep this probe deterministic.
        record.timestamp = now + timedelta(microseconds=index)
        memory.add(record)
    return memory


def collect_results() -> dict[str, object]:
    memory = build_memory()
    return {
        "probe": "working_memory_chinese_tfidf",
        "python": platform.python_version(),
        "working_memory_module": str(Path(working_memory.__file__).resolve()),
        "patch_marker_present": "_cybertown_memory_tokens_v1"
        in Path(working_memory.__file__).read_text(encoding="utf-8"),
        "query_chinese": CHINESE_QUERY,
        "query_english": ENGLISH_QUERY,
        "same_user_chinese": [
            item.id
            for item in memory.retrieve(
                CHINESE_QUERY, user_id="NPC-1::player-1", limit=5
            )
        ],
        "other_user_chinese": [
            item.id
            for item in memory.retrieve(
                CHINESE_QUERY, user_id="NPC-1::player-2", limit=5
            )
        ],
        "same_user_english": [
            item.id
            for item in memory.retrieve(
                ENGLISH_QUERY, user_id="NPC-1::player-1", limit=5
            )
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = collect_results()
    encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    print(encoded, end="")
    if args.output:
        if args.output.exists():
            raise SystemExit(f"refusing to overwrite existing result: {args.output}")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
