from datetime import datetime, timedelta

from hello_agents.memory import MemoryConfig
from hello_agents.memory.base import MemoryItem
from hello_agents.memory.types.working import WorkingMemory, _memory_tokens


def _memory() -> WorkingMemory:
    memory = WorkingMemory(
        MemoryConfig(working_memory_capacity=20, working_memory_tokens=4000)
    )
    now = datetime.now()
    records = [
        (
            "cn-player",
            "玩家说：你好，我叫小林，我正在做一个赛博小镇课程项目。",
            "NPC-1::player-1",
            0.5,
        ),
        (
            "cn-npc",
            "我说：很高兴认识你，小林。",
            "NPC-1::player-1",
            0.6,
        ),
        (
            "other-player",
            "玩家说：我叫小林，但我在做另一个项目。",
            "NPC-1::player-2",
            0.5,
        ),
        (
            "en-player",
            "Player says: my name is Alice and I am building a cyber town course project.",
            "NPC-1::player-1",
            0.5,
        ),
    ]
    for index, (record_id, content, user_id, importance) in enumerate(records):
        memory.add(
            MemoryItem(
                id=record_id,
                content=content,
                memory_type="working",
                user_id=user_id,
                timestamp=now + timedelta(microseconds=index),
                importance=importance,
            )
        )
    return memory


def test_cjk_query_retrieves_same_player_without_cross_player_leakage():
    memory = _memory()
    query = "你还记得我的名字，以及我正在做什么项目吗？"

    same_player = [
        item.id
        for item in memory.retrieve(query, user_id="NPC-1::player-1", limit=5)
    ]
    other_player = [
        item.id
        for item in memory.retrieve(query, user_id="NPC-1::player-2", limit=5)
    ]

    assert "cn-player" in same_player
    assert "other-player" not in same_player
    assert other_player == ["other-player"]


def test_english_word_matching_remains_available():
    memory = _memory()
    results = [
        item.id
        for item in memory.retrieve(
            "What is my name and project?",
            user_id="NPC-1::player-1",
            limit=5,
        )
    ]

    assert results == ["en-player"]


def test_tokenizer_emits_cjk_bigrams_and_english_words():
    tokens = _memory_tokens("我正在做CyberTown项目")

    assert "我正" in tokens
    assert "正在" in tokens
    assert "cybertown" in tokens
    assert "项目" in tokens
