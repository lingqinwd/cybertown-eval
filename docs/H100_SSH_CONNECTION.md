# H100 实验连接说明

## 连接信息

- 主机：`172.18.20.68`
- 账号：`SXL126-CaiLAB-09-H100`
- 当前项目：`/data/czy/cybertown-eval`
- 项目级说明：优先阅读 H100 `/data/czy/AGENTS.md`、`/data/czy/PROJECT_COORDINATION.md` 和 `/data/czy/CURRENT_HANDOFF.md`
- 公钥副本：`docs/h100_hbov_ed25519.pub`
- 公钥指纹：`SHA256:l9HUc5J+6CPX862G6b7aT2a43XF8LLLv8Vy6XTd5BpI`

## 私钥边界

对应私钥只保留在本机的受保护路径中，并由连接脚本通过绝对路径读取。私钥不放入项目目录、压缩包、Git 或报告材料。

```text
E:\HBOV\private_backup\migration_h100_20261120\credentials\hbov_h100_ed25519
```

## 连接示例

```powershell
$key = 'E:\HBOV\private_backup\migration_h100_20261120\credentials\hbov_h100_ed25519'
ssh -i $key -o IdentitiesOnly=yes -o BatchMode=yes `
  'SXL126-CaiLAB-09-H100@172.18.20.68'
```

实验前先检查主机、项目目录、GPU、端口和现有服务。不要停止或覆盖已有服务。新实验使用项目目录下的独立子目录、端口、日志和结果文件。
