# Windows58 独立编译操作指南

适用于通过 VibeKits 调度 Windows58 的操作人员。以 VibeKits Windows x64 3040 的真实记录为例。本次目标是生成可验收的未签名 Release，签名、覆盖、发布分别处理。

## 先选入口

**不改产品代码，想使用 8 GiB，就选本轮已核准、预设为 8 GiB 的独立编译任务。** 如果只有普通仿真 SSH 命令框，没有独立任务入口，不能在命令框把上限改成 8 GiB。3040 控制器也没有可自由输入内存值的参数。需要其他上限时，先确认是否已有相应预算的构建任务。

| 入口 | 限制作用范围 | 已核实的值 |
|---|---|---|
| 仿真 SSH 直接执行 | 该命令及子进程合计 | 512 MiB，最长 120 秒，CPU 20%，最多 32 个进程 |
| 3040 独立 App 编译 | 编译 Job 整棵进程树的提交内存 | 8 GiB，编译阶段最长 3600 秒 |
| 3040 安装包准备、最终打包 | 每个打包 Job | 各 3 GiB |

上限不代表预留的物理内存。普通 SSH 中再启动 PowerShell、后台进程或调整编译器线程数，不能据此认定限额已提高。控制端显示的 targetMemoryBudgetBytes 也不能证明独立 Job 的预算。以编译终态回执为准。

## 1. 连接和只读预检

仓库内的技能文档可直接打开。执行仿真命令前，确认控制端已安装对应技能。

在控制端打开 VibeKits，连接仿真 ID **4240650696**。58 端需运行 VibeKits、已授权仿真、SSH 与 MCP 就绪。核对受信登记中的主机 LAPTOP-LUOPP1CH、Windows、用户名和原 SSH 主机指纹。已有连接优先复用，不中断他人。

在 Mac 控制端可使用下列只读入口。未连接时先在 App 完成连接。不要将完整连接回执或密钥贴到聊天。

```sh
BRIDGE="$HOME/.codex/skills/vibekits-remote-simulator/scripts/invoke.rb"
ruby "$BRIDGE" vibekits.simulator.connection_status '{"routingId":"4240650696"}' |
python3 -c 'import sys,json; d=json.load(sys.stdin)["data"]; print({k:d.get(k) for k in ("routingId","hostname","targetPlatform","connected","sshReady","mcpReady","transport")})'
```

按[构建技能第 1 节](build.md)运行 Inspect-Win58.ps1。脚本只检查工具、会话和空间。另查物理可用内存、系统提交余量、D 盘可用空间和其他任务。3040 的 App 编译准入要求可用物理内存至少 5.75 GiB、D 盘至少 8 GiB。运行中可用物理内存低于 2 GiB、D 盘低于 4 GiB 或提交余量低于 8% 会触发停止。其他阶段按对应任务实际要求检查。

## 2. 确认本轮有可用任务

从本轮构建登记取得任务名、任务路径、工作根目录、已审核的启动文件和摘要、源码提交、版本、架构。仅接受本轮专用目录。**3040 已结束且构建目录已清理，禁止重放旧任务。**

在 58 的已授权 PowerShell 入口执行下列只读检查。通过仿真发送时，把实际值填入后按构建技能编码，不使用交互式输入。

```powershell
$TaskName = '<本轮已登记的任务名>'
$TaskPath = '\'  # 若登记在子目录，填登记路径
$Root = 'D:\KEMI-Test\tmp\<本轮工作目录>'
$ErrorActionPreference = 'Stop'
$t = Get-ScheduledTask -TaskName $TaskName -TaskPath $TaskPath
$t | Select-Object TaskName,TaskPath,State
$t.Principal | Select-Object UserId,LogonType,RunLevel
$t.Actions | Select-Object Execute,Arguments,WorkingDirectory
Get-ScheduledTaskInfo -InputObject $t | Select-Object LastRunTime,LastTaskResult
Get-ChildItem -LiteralPath $Root -File |
  Where-Object Name -Match '^(worker-dispatch|app-compiler|app-release-intent|app-unsigned-artifact)'
```

3040 使用活动用户会话、最低权限、按需运行、无定时触发、重复启动忽略。动作是固定 Python 解释器和已审核的专用调度脚本。该脚本会检查输入，再调用编译控制器和独立 Job。**只有已登记同类任务才适用下面的启动示例。** 若没有任务，按[构建手册](build.md)完成本轮源码和工具链冻结、资格检查、依赖准备与独立 Worker 交付。仅安装技能不会自动注册任务。不要临时注册任意命令或改变执行策略。

## 3. 启动一次

**给接手同事的交接模板**（尖括号必须替换）

> 使用 Windows58 的已批准独立 App 编译任务，要求 Job 总提交内存上限 8589934592 字节。源码为 <仓库及完整提交>，目标 <版本和架构>，任务 <完整任务路径和名称>，根目录 <本轮绝对路径>，入口 <审核过的文件和 SHA-256>。核对在途事务后只启动一次。回报编译和调度两份终态、内存上限与峰值、产物路径和摘要。仅编译，不签名、不安装。

从已审核的 Worker 配置或绑定的控制器源码确认 8 GiB，3040 对应的调用为 `OwnedBuildJob(memory_bytes=8*GIB)`，其中 GIB 为 1024³。核对本轮版本的控制器和工具摘要，不要靠任务名称判断。若没有预配置任务，先让构建环境负责人交接本轮入口和清单，不能凭旧回执自行重建旧任务。

仅当目标、用户、工作目录、动作及摘要均与本轮登记一致，资源达标，原任务未启动且无在途构建时执行。以下接续上面的 PowerShell 变量；不同 SSH 调用不共享变量。

```powershell
if ($t.State -ne 'Ready' -or $t.Actions.Count -ne 1 -or
    $t.Actions[0].WorkingDirectory -ne $Root) { throw '任务状态或目录不符' }
foreach ($name in 'worker-dispatch-start.json','worker-dispatch-terminal.json',
                  'app-release-intent.json','app-compiler-start.json',
                  'app-compiler-terminal.json','app-unsigned-artifact.json') {
    if (Test-Path -LiteralPath (Join-Path $Root $name)) { throw '已有执行记录，先对账' }
}
Start-ScheduledTask -InputObject $t
```

启动请求成功只说明已提交。不要在普通 SSH 中直接运行编译脚本。3040 通过独立 Worker 在自己的环境中设置 CARGO_BUILD_JOBS=1 和 CMAKE_BUILD_PARALLEL_LEVEL=1。它们用于降低并发，不提高内存上限。控制端临时设置的环境变量不会自动传给任务计划程序。

## 4. 查看进度和确认上限

在 58 的 PowerShell 中只读查询，将工作根替换为本轮实际目录。

```powershell
$Root = 'D:\KEMI-Test\tmp\<本轮工作目录>'
foreach ($name in 'worker-dispatch-start.json','app-compiler-start.json',
                  'app-compiler-terminal.json','worker-dispatch-terminal.json') {
    $file = Join-Path $Root $name
    if (Test-Path -LiteralPath $file) { Get-Content -LiteralPath $file -Raw }
}
Get-Item -LiteralPath (Join-Path $Root 'app-compiler.log') -ErrorAction SilentlyContinue |
  Select-Object Length,LastWriteTime
$file = Join-Path $Root 'app-compiler-terminal.json'
if (Test-Path -LiteralPath $file) {
    $r = Get-Content -LiteralPath $file -Raw | ConvertFrom-Json
    [pscustomobject]@{
        LimitGiB = $r.job.configuredJobMemoryBytes / 1GB
        PeakGiB = [math]::Round($r.job.peakJobCommitBytes / 1GB,2)
        Active = $r.job.active
        ExitCode = $r.exitCode
        Reason = $r.reason
    }
}
```

编译通过要求编译器 exitCode 为 0、reason 为 null、active 为 0，调度器 exitCode 为 0 且 failure 为 null。再核 app-unsigned-artifact.json、完整 Release 目录、产品版本、架构、依赖和摘要。签名发布另按[发布技能](../SKILL.md)执行。

## 5. 故障与断线

| 现象 | 处理 |
|---|---|
| 84 / busy | 普通命令入口正忙。先核对原事务，避免同时派发第二个构建。 |
| 82 / memory_limit | 普通命令 Job 超限。核实编译是否误放在 SSH 内。 |
| 81 / wall_time_limit | 普通命令超时。核对独立 Worker 的启动和终态文件。 |
| APP_BUILD_RUNTIME_RESOURCE_GUARD | 查看物理内存、系统提交余量和 D 盘空间。提高 Job 上限不能补足机器资源。 |
| SSH 断开或终态缺失 | 重连原 ID，核 PID、创建时间、任务状态和日志增量。先查原任务，不能凭 SSH 超时判定失败。 |
| 只有 --job-memory-bytes 参数 | 仓内 check_windows_native_oom_resume.py 只验证计划预算，不能修改或启动实际编译。 |

## 6. 可核对的历史样本

3040 源码提交 cac8606290979a3c309bbdd39a39a726ba334679。现场调度链为 Fleet3040TaskR3.xml → DispatchWin58Compile3040R3.py → BuildWin58Main.py 的 compile_release → BuildWindowsApp6813R2.py 的 compile_app → OwnedBuildJob。这些是历史现场文件名，不是仓库通用命令。

编译终态摘录如下。

```json
{"exitCode":0,"reason":null,"job":{"active":0,"totalProcesses":357,"peakJobCommitBytes":2008375296,"configuredJobMemoryBytes":8589934592,"limitFlags":8712},"elapsedSeconds":838.8}
```

本次峰值约 1.87 GiB，调度器总耗时 884.68 秒。3040 复用了验证过的原生中继，不能用这个峰值估算 Rust 全量链接。参考 [58 原生编译内存事故](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/incidents/WINDOWS58_NATIVE_6GIB_OOM_RECOVERY_20261117.md)和[3040 发布验收](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/WINDOWS58_3040_MARKET_20261219.md)。

结束后只清理本轮已确认闲置的生成物，记录路径、文件数、逻辑字节和卷可用空间变化，保留正式包、源码、凭据、必要证据和仍在用的回退资产。仅释放本轮新建的连接。
