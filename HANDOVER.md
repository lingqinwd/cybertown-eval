# 赛博小镇结课材料与三端复现实验交接文档

更新日期：2026-12-04

这份文档用于在当前对话中断后，从新的 Codex 对话继续执行。不要把密钥、令牌或完整环境文件写入仓库。

## 项目口径

- 报告/仓库题目：`赛博小镇：多智能体叙事系统的可治理性设计`
- 游戏内名称：`晨曦镇`
- 学号：`S202688029`
- 姓名：`陈志远`
- 结构：中央中枢 + 关系广场、记忆档案馆、证据回放台、静默花园四个可进入街区
- 当前 Git 提交：以 `git rev-parse --short HEAD` 与最终提交记录为准
- GitHub：<https://github.com/lingqinwd/cybertown-eval>

## 本轮用户要求

1. 在 AUP Strix Halo（AMD Radeon 8060S）、H100、本地电脑三端完成同一套可比实验；历史交接记录中的 R9700 是旧标签，本轮不再沿用。
2. AUP 的部署与固定探针已经完成；本轮没有把固定探针包装成完整 2 次预热 + 10 次正式矩阵。
3. 本地对照使用 1.5B 模型，不部署本地 8B。
4. H100 当前主路径为 Qwen3-8B；另有 DeepSeek API 对照和 Qwen2.5-1.5B 对照。
5. AUP、H100、本地结果生成新的图 2—5；保留原始 CSV/JSON 和测试条件，差异要单独标注，不得静默改数据。
6. 报告题目使用“赛博小镇”，晨曦镇只作为游戏内名称；删除原图 7 并顺延图号。
7. 重新生成全部报告材料并核验本地部署运行视频：正式 PDF、声明表、README.pdf、可编辑源文件、参考文献 PDF、本地签名图和视频链接。
8. 学号为 `S202688029`；手写签名来自用户最新上传图片。
9. 每个阶段完成后向用户做精简汇报；不要等待用户回复才进入下一阶段。

## 三端路径与安全边界

### 本地电脑

- 项目：`E:\graduate_student\AI\cybertown-eval`
- 结课材料：`E:\graduate_student\AI\结课报告\晨曦镇_结课报告提交材料`
- 不要把任何 H100/API 密钥复制到本地仓库、压缩包、报告或视频。

### H100

- 地址：`172.18.20.68`
- 账号：`SXL126-CaiLAB-09-H100`
- 现有项目：`/data/czy/cybertown-eval`
- 密钥文件位置（只读取，不输出内容）：`/data/czy/secrets/deepseek_api`
- 为了可复现安装，在 `czy` 目录下建立隔离目录，例如：
  `/home/SXL126-CaiLAB-09-H100/czy/cybertown-eval-video-repro`
- 不停止或覆盖现有服务；新实验使用独立目录、端口、日志和结果目录。

### AUP

- 本轮实际核验硬件为 AMD Radeon 8060S / Strix Halo；远端项目目录为 /home/jovyan/cybertown-eval-aup。
- 远端 Python 为 /home/jovyan/cybertown-eval-aup/.venv_rocm/bin/python，修复后探针和旧补丁副本均保留。
- AUP 页面当前为 Stopped；本轮没有遗留推理、Qdrant 或治理服务。
- AUP 固定探针原始结果位于 /home/jovyan/cybertown-eval-aup/experiments/chinese_working_memory_before_aup_strix_halo_20261202.json 和 /home/jovyan/cybertown-eval-aup/experiments/chinese_working_memory_after_aup_strix_halo_20261202.json。
- 如需补跑，只在实际样本窗口启动，先核验 GPU/端口/模型，再导出原始 JSON/CSV，完成后立即停止并核验 Stopped；不把登录信息写入任何文件。

## 统一实验设计

- 固定同一组多轮 NPC 对话、记忆开关、合法动作和越权动作脚本。
- 每个条件预热 2 次，正式重复 10 次；若资源限制导致次数变化，记录实际次数。
- 记录首 token 延迟、总延迟、平均值、中位数、P95、吞吐、错误率、跨轮召回率。
- 记录治理决策、最终状态摘要/哈希、目录摘要、`trace_id` 和证据链校验结果。
- AUP 先读取实际加载模型名称，不能凭经验写成 Qwen2.5-1.5B。
- 图 2—5由原始数据脚本生成，不手工修改柱高或标签。

## 当前进度与恢复顺序

1. 环境、固定失败样例和中文 WorkingMemory 修复已完成；英文检索和 (NPC, player) 隔离回归通过。
2. 本地完整 pytest 已通过 158 项；三端 H100、local-workstation、aup-strix-halo 确定性治理回放的 decision_hash、final_state_hash、catalog_hash 全部一致。
3. 图 2—5 已由脚本读取保留原始 CSV/MD 重新生成，数据清单为 experiments/figure_data_recheck_20261202.json；旧结果不覆盖。
4. 报告/HANDOVER/提交材料重建阶段：统一题目和学号、更新七条件矩阵、保留图 2—5、展示中心主图和四个街区、补齐 P6 自评、参考文献 PDF、手写签名、README.pdf，并进行逐页渲染核验。
5. 七条件正式矩阵已经完成。首 token 延迟、吞吐、NPC 文字质量盲评和外部独立用户复现没有进入本轮统计，报告将这些指标保留为边界说明。

## 当前已知限制

- AUP Qwen 与 AUP DeepSeek API 均完成 2 次预热加 10 次正式重复，记忆开/关各 60 条正式逐轮记录；AUP 服务器已停止。
- H100 Qwen3-8B、H100 Qwen2.5-1.5B 与 H100 DeepSeek API 均完成同一正式矩阵，原始 CSV、summary、trace 和 SHA-256 清单已归档。
- 首 token 延迟与吞吐没有原始字段，图表和报告均标为 unavailable。
- 本地 Godot 与 FastAPI 已用 OBS 完成 17 分 41 秒录制，提交版视频为 `docs/video/赛博小镇_本地部署运行演示_20261204.mp4`，约 50 MB。

## AUP 新账号恢复入口（2026-12-03）

- 新账号配置、模型路径、Qdrant、DeepSeek 环境变量、正式矩阵、归档和停止顺序见 `docs/AUP_NEW_ACCOUNT_RUNBOOK_20261203.md`。
- AUP 远端项目推荐使用 `~/cybertown-eval-aup`，本地 Qwen 权重推荐使用 `~/models/Qwen2.5-1.5B-Instruct`。服务启动必须设置 `SERVE_MODEL_ID` 为本地绝对路径并启用 Transformers 离线模式。
- `tools/aup_session.sh` 提供 `check`、`start-model`、`run-local`、`run-deepseek`、`matrix-status` 和 `stop`。长矩阵在远端后台运行，PID、日志和 `experiments/aup_session/status.json` 承载状态。
- 2026-12-03 AUP 会话验证本地 Qwen 服务可以在上述绝对路径下加载并在 `127.0.0.1:8001` 健康返回，随后完成 Qwen 与 DeepSeek API 正式矩阵并生成本地归档。
- CUA 只用于启动和短状态检查。长时间采样不再放在同一浏览器工具轮次中，发生断流或工具返回挂起时从 `.codex/recovery/checkpoint.json` 恢复。

## 禁止事项

- 不提交 `.env`、API key、SSH 私钥、完整日志中的密钥或个人隐私。
- 不把一次成功请求写成统计结论。
- 不把不同模型的文字回复一致性写成治理一致性。
- 不删除原始结果；新结果与旧结果要有来源和条件说明。
