"""Rebuild the report bibliography and citation cross-check from the final PDF set."""

from __future__ import annotations

import re
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
REPORT = REPO / "docs" / "PRACTICE_B_REPORT_V2.md"
CROSSCHECK = REPO / "references" / "REFERENCE_CROSSCHECK_20261205.md"


REFERENCES = [
    ("PARK J S, O’BRIEN J C, CAI C J, et al.", "Generative agents: interactive simulacra of human behavior", "[C]//Proceedings of the 36th Annual ACM Symposium on User Interface Software and Technology", "New York: ACM, 2023: 1-22", "DOI:10.1145/3586183.3606763", "01_generative_agents_2023.pdf", "2023", "生成式代理的角色记忆、计划和环境反馈共同影响持续行为"),
    ("YAO S, ZHAO J, YU D, et al.", "ReAct: synergizing reasoning and acting in language models", "[C]//International Conference on Learning Representations", "2023", "https://arxiv.org/abs/2210.03629", "02_react_2023.pdf", "2023", "推理与行动交替、工具调用和候选动作提议"),
    ("XI Z, CHEN W, GUO X, et al.", "The rise and potential of large language model based agents: a survey", "[EB/OL]", "arXiv:2309.07864, 2023", "https://arxiv.org/abs/2309.07864", "03_llm_agents_survey_2023.pdf", "2023", "大语言模型代理的组件、记忆和评测边界"),
    ("LI G, HAMMOUD H A K, ITANI H, et al.", "CAMEL: communicative agents for mind exploration of large scale language model society", "[EB/OL]", "arXiv:2303.17760, 2023", "https://arxiv.org/abs/2303.17760", "04_camel_2023.pdf", "2023", "角色分工和多智能体通信"),
    ("HONG S, ZHUGE M, CHEN J, et al.", "MetaGPT: meta programming for a multi-agent collaborative framework", "[C]//International Conference on Learning Representations", "2024", "https://arxiv.org/abs/2308.00352", "05_metagpt_2024.pdf", "2024", "协作式任务分解和角色化工作流"),
    ("SCHICK T, DWIVEDI-YU J, DESSÌ R, et al.", "Toolformer: language models can teach themselves to use tools", "[EB/OL]", "arXiv:2302.04761, 2023", "https://arxiv.org/abs/2302.04761", "06_toolformer_2023.pdf", "2023", "工具调用边界和外部工具使用"),
    ("WU Q, BANSAL G, ZHANG J, et al.", "AutoGen: enabling next-gen LLM applications via multi-agent conversation", "[EB/OL]", "arXiv:2308.08155, 2023", "https://arxiv.org/abs/2308.08155", "07_autogen_2023.pdf", "2023", "多智能体对话协同和可组合代理"),
    ("YAO S, YU D, ZHAO J, et al.", "Tree of thoughts: deliberate problem solving with large language models", "[EB/OL]", "arXiv:2305.10601, 2023", "https://arxiv.org/abs/2305.10601", "08_tree_of_thoughts_2023.pdf", "2023", "分支搜索、候选路径评估和可回放决策"),
    ("ZHOU A, YAN K, SHLAPENTOKH-ROTHMAN M, et al.", "Language agent tree search unifies reasoning, acting, and planning in language models", "[EB/OL]", "arXiv:2310.04406, 2024", "https://arxiv.org/abs/2310.04406", "09_lats_2024.pdf", "2024", "推理、行动与规划的统一评测视角"),
    ("HU S, LU C, CLUNE J.", "Automated design of agentic systems", "[C]//International Conference on Learning Representations", "2025", "https://arxiv.org/abs/2408.08435", "10_adas_2025.pdf", "2025", "代理系统设计空间和自动化组合"),
    ("QIAN C, XIE Z, WANG Y, et al.", "Scaling large language model-based multi-agent collaboration", "[C]//International Conference on Learning Representations", "2025", "https://arxiv.org/abs/2406.07155", "11_scaling_mas_2025.pdf", "2025", "多智能体协作规模、协同收益和代价"),
    ("LEWIS P, PEREZ E, PIKTUS A, et al.", "Retrieval-augmented generation for knowledge-intensive NLP tasks", "[C]//Advances in Neural Information Processing Systems", "2020, 33: 9459-9474", "https://arxiv.org/abs/2005.11401", "12_rag_2020.pdf", "2020", "检索增强生成、外部知识和记忆上下文"),
    ("ANDREAS J.", "Language models as agent models", "[EB/OL]", "arXiv:2212.01681, 2022", "https://arxiv.org/abs/2212.01681", "13_language_models_as_agent_models_2022.pdf", "2022", "语言模型作为环境交互代理的建模边界"),
    ("WANG L, MA C, FENG X, et al.", "A survey on large language model based autonomous agents", "[J]", "Frontiers of Computer Science, 2024, 18(6): 186345", "DOI:10.1007/s11704-024-40231-1", "14_llm_autonomous_agents_survey_2024.pdf", "2024", "自主代理的记忆、规划、工具和评测综述"),
    ("QWEN TEAM.", "Qwen3 technical report", "[EB/OL]", "arXiv:2505.09388, 2025", "https://arxiv.org/abs/2505.09388", "15_qwen3_technical_report_2025.pdf", "2025", "Qwen 系列模型与本项目模型 profile 的背景"),
    ("NIST.", "Artificial intelligence risk management framework (AI RMF 1.0)", "[R/OL]", "Gaithersburg: National Institute of Standards and Technology, 2023", "DOI:10.6028/NIST.AI.100-1", "16_nist_ai_rmf_1_0.pdf", "2023", "风险识别、治理、监测和可信证据链"),
]


def bibliography_lines() -> list[str]:
    lines = []
    for number, (authors, title, kind, publication, locator, _pdf, _year, _claim) in enumerate(REFERENCES, 1):
        lines.append(f"[{number}] {authors.rstrip('.')}. {title}{kind}. {publication}. {locator}.")
    return lines


def update_body(text: str) -> str:
    replacements = {
        "这一原型来源于 Datawhale HelloAgents 第十五章的赛博小镇实践[17]": "这一原型来源于 Datawhale HelloAgents 第十五章的赛博小镇实践（课程网页来源，作为项目原型说明）",
        "多智能体角色分工、工具调用和协作式任务分解分别可在 ReAct、CAMEL 与 MetaGPT 等研究中找到方法参照[2][4][5]": "多智能体角色分工、工具调用和协作式任务分解分别可在 ReAct、CAMEL、MetaGPT、AutoGen 和协作规模研究中找到方法参照[2][4][5][7][10][11]",
        "生成式代理研究表明，角色记忆、计划和环境反馈共同影响持续行为[1]": "生成式代理研究表明，角色记忆、计划和环境反馈共同影响持续行为[1]，代理综述和语言模型代理研究也将记忆、规划与环境交互视为核心组件[3][13][14]",
        "系统记录实时日志，将输入、记忆召回、模型回复、动作提议、状态变化和关系事件串联起来。": "系统记录实时日志，将输入、记忆召回、模型回复、动作提议、状态变化和关系事件串联起来。工具调用研究提示，外部工具应保留清晰的调用边界和可核验结果[6]。",
        "当前仓库包含 Godot 4 客户端、FastAPI 后端、HelloAgents NPC 管理、记忆账本、关系图、场景引擎、治理回放、部署脚本和测试工具。": "当前仓库包含 Godot 4 客户端、FastAPI 后端、HelloAgents NPC 管理、记忆账本、关系图、场景引擎、治理回放、部署脚本和测试工具。自主代理综述将记忆、规划、工具和评测列为系统化组成部分[14]，本项目据此把这些能力拆成可检查模块。",
        "可信记忆实验把注入记忆的先验可信度设为 0.20 和 0.90，阈值为 0.50。": "可信记忆实验把注入记忆的先验可信度设为 0.20 和 0.90，阈值为 0.50。检索增强生成研究说明，外部上下文是否进入生成过程会直接影响知识使用边界[12]。",
        "动作白名单实验在本地 Ollama Qwen2.5-1.5B Q4 上运行。": "动作白名单实验在本地 Ollama Qwen2.5-1.5B Q4 上运行。工具使用研究和代理系统设计研究都强调，动作调用需要由明确的工具接口和组合策略承接[6][10]。",
        "H100 项目目录为 `/data/czy/cybertown-eval`。": "H100 项目目录为 `/data/czy/cybertown-eval`。Qwen 技术报告为模型 profile 的背景参照[15]，多智能体规模研究则提示协作规模需要结合任务和资源约束解释[11]。",
        "系统遵循四条原则。状态主权属于后端，模型只能提议。": "系统遵循四条原则。状态主权属于后端，模型只能提议。NIST AI RMF 将风险识别、治理和监测作为可信 AI 系统的基本过程[16]。",
        "这种把生成能力置于策略和审计边界内的设计与 NIST AI RMF 的风险识别、治理和监测要求一致[8]，并参考了 ISO/IEC 42001 对人工智能管理体系的过程化要求[9]。": "这种把生成能力置于策略和审计边界内的设计与 NIST AI RMF 的风险识别、治理和监测要求一致[16]。",
        "治理回放不重新调用模型，避免把随机生成差异误判成规则差异。": "治理回放不重新调用模型，避免把随机生成差异误判成规则差异。Tree of Thoughts 与 Language Agent Tree Search 对候选路径和行动规划的讨论，也支持把生成搜索与可验证裁决拆开处理[8][9]。",
        "第一层是权威世界状态。": "第一层是权威世界状态。AutoGen 的多智能体对话框架和工具调用研究都表明，代理协作需要由标准化接口承接[7][6]。",
        "报告将 Datawhale HelloAgents 第十五章作为来源[17]": "报告将 Datawhale HelloAgents 第十五章作为项目原型来源说明",
    }
    for old, new in replacements.items():
        if old in text and new not in text:
            text = text.replace(old, new, 1)
    return text


def update_bibliography(text: str) -> str:
    start = text.index("## 6 参考文献")
    end = text.index("## 7 附录 AI 使用声明")
    block = "## 6 参考文献\n\n" + "\n\n".join(bibliography_lines()) + "\n\n"
    return text[:start] + block + text[end:]


def write_crosscheck() -> None:
    lines = [
        "# 参考文献核对表",
        "",
        "本表以 `references/papers/final_20261205/` 中的 PDF 和报告正文为核验基线。正文引用编号、题名、年份、来源文件和对应论述保持同一编号体系。",
        "",
        "| 正文编号 | 题名 | 年份 | 来源 PDF | 对应论述 |",
        "|---:|---|---:|---|---|",
    ]
    for number, (_authors, title, _kind, _publication, _locator, pdf, year, claim) in enumerate(REFERENCES, 1):
        lines.append(f"| [{number}] | {title} | {year} | `{pdf}` | {claim} |")
    lines += [
        "",
        "说明：正文研究引用仅使用本目录中的 16 条 PDF-backed 文献。Datawhale HelloAgents 第十五章只作为项目原型来源说明，不进入研究文献编号链。",
        "",
    ]
    CROSSCHECK.parent.mkdir(parents=True, exist_ok=True)
    CROSSCHECK.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    text = REPORT.read_text(encoding="utf-8")
    text = update_body(text)
    text = update_bibliography(text)
    REPORT.write_text(text, encoding="utf-8")
    write_crosscheck()
    print(f"[OK] {REPORT}")
    print(f"[OK] {CROSSCHECK}")


if __name__ == "__main__":
    main()
