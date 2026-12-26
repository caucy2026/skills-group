---
name: vibekits-windows-build-sign
description: 通过 VibeKits 远程仿真在 Windows 58 以 8 GiB 独立任务编译 Windows x64 程序并用硬件令牌完成 Authenticode 签名、签名卸载器和最终 Setup 验签。用于从其他电脑接手、断线续查、签名窗口不可见、失败恢复和交付核验。含 VibeKits Flutter/Rust 专项及通用 Windows 程序分支。双机分工、商店提交、安装和发布另行处理。
---

# 通过 VibeKits 在 58 编译与签名

## 58 上用 8 GiB 编译

先读[独立编译、进度与断线续查](references/independent-build.md)。普通仿真 SSH 命令上限 512 MiB。使用已登记的 8 GiB 编译 Worker，SSH 只调度、查状态。安装技能不会创建任务。先核本轮任务与源码，再看编译终态 configuredJobMemoryBytes 是否为 8589934592。只有验收通过的完整 Release 才交接签名。

## 从零开始

在控制端读取本技能和产品仓库 AGENTS.md、本机环境约定、[执行资格规则](https://github.com/caucy2026/vibekits/blob/main/docs/development/COMPILATION_DEPLOYMENT_RULES_20261023.md)。技能内操作步骤可离线查阅，产品源码和事故记录链接需要相应仓库的访问权限。没有原开发电脑也可以直接读仓库版。

1. **先确定目标。** 写明仓库、目标分支和完整 SHA、版本与架构、程序类型、要交付的文件、是否包含签名或安装。用户只要构建就停在未签名制品。只要签名就先验已有输入。写技能、查询或模拟演练均不启动正式事务。
2. **查现有事务。** 先读现有连接、目标身份、工作登记、占用和最近一次回执。断线可能发生在签名之后。已在进行就续查，禁止重复启动。先读[仿真和编译](references/build.md)，实跑[只读预检](scripts/Inspect-Win58.ps1)。
3. **冻结、构建与验证。** 其他产品按其构建脚本、签名主体和打包规则；VibeKits 用本文的 Flutter、Rust relay、资源与 Inno 专项。原始源码、运行时、正式安装版和产物分开。编译后先验完整 Release 目录和版本，再生成独立的签名前清单。
4. **涉及签名前**完整读[签名操作与恢复](references/sign.md)。确定已授权的产品、证书、输入哈希和交付范围。SSH 只做受控准备和读回，硬件签名入口必须由 VibeKits app_control 在登录用户的活动桌面启动。PIN 由持有人在 Windows 正常窗口输入。绝不索取、记录或自动输入。
5. **按顺序完成签名。** 对 VibeKits 依次为内层 → 刷新签后中继清单并验包 → Inno Prepare → 唯一卸载器存根签名 → Inno Final → 外层 Setup 签名 → 最终哈希和独立全量验签。任一步失败，保留原事务，先对账已签字节。不能只给外层签名。
6. **交付前**按[验收与首败定位](references/acceptance.md)回读结果，清理自有临时生成物，恢复入口和原连接。若只要求构建签名，不覆盖 58 正在运行的 VibeKits，不上传商店。

## 首次联通的预期结果

历史设备别名 58，已登记仿真 ID `4240650696`。它与办公连接 ID 不同。必须与受信设备记录核对，不能仅凭本文的号码、内网 IP 或首次握手自证身份。2026-12-23 从原有仿真通道只读确认 Windows、原指纹、SSH 和 MCP 就绪。预检返回 currentSession=0，Explorer 在 Session 1，八个工具候选路径存在。盘余约 10.8 GiB，未据此放行编译。当前会话号、空间、证书、设备和工具版本必须重查。

## 如何验证技能

在本技能目录运行下列命令。只检查文档、脚本契约和回执判定，不需连接设备或提供证书。

```sh
python3 -B scripts/check_skill.py
```

如需全局使用，检查同名技能差异后把整个目录复制到当前电脑的 Codex 技能根目录，保留 references 和 scripts。独立自检在技能目录执行。若要同时核对打包参数，请从最新 VibeKits 仓库根运行本技能检查器的绝对路径。

新接手者从[编译手册第 1 节](references/build.md)做真实只读检查，留本次身份比对结论、空间和工具缺口。Windows 当前用户和仿真权限以平台为准。如果本机有 `vibekits-remote-simulator`、`kemi-windows-device-lab`、`kemi-windows-remote-signing`、`vibekits-release-error-preflight`、`kemi-storage-cleanup`，按相应阶段读取；双机编译签名用 `kemi-windows-two-node-release`，不套单机目录。
