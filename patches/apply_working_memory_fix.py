#!/usr/bin/env python3
"""Patch hello-agents working-memory retrieval for no-space Chinese text.

The upstream ``WorkingMemory`` implementation uses sklearn's default
word-level tokenizer. For Chinese sentences with no spaces, a query and a
stored dialogue often have no identical word token, so both TF-IDF and the
keyword fallback score zero. This patch adds a dependency-free hybrid
tokenizer: English/number tokens keep the upstream two-character word
behaviour, while contiguous CJK runs contribute overlapping character
bigrams. The existing ``user_id`` filter remains untouched.
"""

from __future__ import annotations

import argparse
import importlib.util
import pathlib
import re
import shutil
import sys


MARKER = "_cybertown_memory_tokens_v1"
LEGACY_MARKER = "退化为按时间倒序返回最近记忆"
IMPORT_ANCHOR = "import heapq\n"
VECTOR_ANCHOR = "vectorizer = TfidfVectorizer(stop_words=None, lowercase=True)"

HELPER = '''
# _cybertown_memory_tokens_v1: preserve English words and add CJK bigrams.
_CJK_RUN = re.compile(r"[\\u3400-\\u4dbf\\u4e00-\\u9fff\\uf900-\\ufaff]+")
_NON_CJK_WORD = re.compile(r"(?u:\\b\\w\\w+\\b)")


def _memory_tokens(text: str):
    """Tokenize English as before and CJK runs as overlapping bigrams."""
    tokens = []
    source = text or ""
    cursor = 0
    for match in _CJK_RUN.finditer(source):
        # Isolate non-CJK spans so an English word adjacent to Chinese still
        # gets the same token as the upstream word-level analyzer.
        prefix = source[cursor:match.start()]
        tokens.extend(item.group(0).lower() for item in _NON_CJK_WORD.finditer(prefix))
        token = match.group(0).lower()
        if len(token) == 1:
            tokens.append(token)
        else:
            tokens.extend(token[index:index + 2] for index in range(len(token) - 1))
        cursor = match.end()
    suffix = source[cursor:]
    tokens.extend(item.group(0).lower() for item in _NON_CJK_WORD.finditer(suffix))
    return tokens
'''


def locate_working_py() -> pathlib.Path:
    spec = importlib.util.find_spec("hello_agents")
    if spec is None or not spec.origin:
        sys.exit("找不到 hello_agents，请先 pip install 'hello-agents>=0.2.4,<=0.2.9'")
    path = pathlib.Path(spec.origin).parent / "memory" / "types" / "working.py"
    if not path.is_file():
        sys.exit(f"找不到目标文件：{path}")
    return path


def _remove_legacy_fallback(text: str) -> str:
    """Remove the old zero-score recency fallback before applying v1."""
    if LEGACY_MARKER not in text:
        return text
    pattern = re.compile(
        r"\n[ \t]*# 中文无空格场景下 TF-IDF/关键词可能全为 0,退化为按时间倒序返回最近记忆\n"
        r"[ \t]*if not scored_memories:\n"
        r"[ \t]*recent = sorted\(filtered_memories, key=lambda m: m\.timestamp, reverse=True\)\n"
        r"[ \t]*return recent\[:limit\]\n"
    )
    cleaned, count = pattern.subn("\n", text, count=1)
    if count:
        return cleaned
    fallback = re.compile(
        r"\n[ \t]*if not scored_memories:\n"
        r"[ \t]*recent = sorted\(filtered_memories, key=lambda m: m\.timestamp, reverse=True\)\n"
        r"[ \t]*return recent\[:limit\]\n"
    )
    return fallback.sub("\n", text, count=1)[0]


def _apply(text: str) -> str:
    if MARKER in text:
        return text

    text = _remove_legacy_fallback(text)
    if IMPORT_ANCHOR not in text:
        raise SystemExit("未找到 import heapq 锚点，hello-agents 版本可能已变化")
    text = text.replace(IMPORT_ANCHOR, IMPORT_ANCHOR + "import re\n" + HELPER, 1)

    if VECTOR_ANCHOR not in text:
        raise SystemExit("未找到 TF-IDF 初始化锚点，hello-agents 版本可能已变化")
    text = text.replace(
        VECTOR_ANCHOR,
        "vectorizer = TfidfVectorizer(analyzer=_memory_tokens, lowercase=False)",
        1,
    )

    start_anchor = "            if query_lower in content_lower:\n"
    end_anchor = "\n\n            # "
    start = text.find(start_anchor)
    if start < 0:
        raise SystemExit("未找到关键词匹配起点，hello-agents 版本可能已变化")
    end = text.find(end_anchor, start)
    if end < 0:
        raise SystemExit("未找到关键词匹配终点，hello-agents 版本可能已变化")
    keyword_block = '''            if query_lower in content_lower:
                keyword_score = len(query_lower) / len(content_lower)
            else:
                # Keep the upstream split matcher for English-only text.
                if _CJK_RUN.search(query_lower) or _CJK_RUN.search(content_lower):
                    query_words = set(_memory_tokens(query_lower))
                    content_words = set(_memory_tokens(content_lower))
                else:
                    query_words = set(query_lower.split())
                    content_words = set(content_lower.split())
                intersection = query_words.intersection(content_words)
                if intersection:
                    keyword_score = len(intersection) / len(query_words.union(content_words)) * 0.8'''
    text = text[:start] + keyword_block + text[end:]
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description="修复中文工作记忆检索")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="只检查是否已打补丁")
    group.add_argument("--revert", action="store_true", help="从 .bak 还原")
    args = parser.parse_args()

    path = locate_working_py()
    backup = path.with_suffix(path.suffix + ".bak")
    text = path.read_text(encoding="utf-8")
    patched = MARKER in text

    if args.check:
        print(f"目标文件: {path}")
        print(f"已打补丁: {patched}")
        return 0 if patched else 1

    if args.revert:
        if not backup.is_file():
            sys.exit(f"没有备份文件，无法还原：{backup}")
        shutil.copy2(backup, path)
        print(f"已从备份还原: {backup} -> {path}")
        return 0

    if patched:
        print(f"已打过补丁，跳过: {path}")
        return 0

    # Keep the first pristine package copy as the only rollback point. If a
    # previous legacy patch already created .bak, restore that pristine copy
    # before applying the new tokenizer.
    if LEGACY_MARKER in text and backup.is_file():
        shutil.copy2(backup, path)
        text = path.read_text(encoding="utf-8")
    elif not backup.is_file():
        shutil.copy2(path, backup)
        print(f"已备份原文件: {backup}")

    patched_text = _apply(text)
    path.write_text(patched_text, encoding="utf-8")

    if MARKER not in path.read_text(encoding="utf-8"):
        sys.exit("写入后复核失败，请手工检查")
    print(f"中文分词补丁已应用: {path}")
    print("提示：需要重启后端进程才会生效（记忆管理器在启动时初始化）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
