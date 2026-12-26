# 仿真、源码和 Windows 编译

先看[8 GiB 独立编译入口](independent-build.md)，确认已有任务和工作根。

## 1. 在控制端连接 58

先读 `vibekits.simulator.connection_status`，复用已连接且身份匹配的会话，记录本轮是否新建。未连接时用已授权的仿真 ID 调 `vibekits.simulator.connect`，参数示例：

```json
{"routingId":"4240650696"}
```

逐项核对 connected、routingId、targetPlatform=windows、transport=p2p_or_relay、sshReady、mcpReady、hostname、sshUsername 和 sshHostKeyFingerprint。后几项对照独立受信登记或上次已核实的基线。首次登记、指纹变化或授权拒绝时停止操作，不替换 known_hosts。用 `vibekits.simulator.catalog` 对照当前版本工具定义，不从旧日志猜参数。无原生 MCP 的 Mac 控制端可以用已安装的仿真技能桥：

```sh
BRIDGE="$HOME/.codex/skills/vibekits-remote-simulator/scripts/invoke.rb"
ruby "$BRIDGE" vibekits.simulator.connection_status '{}'
```

原始返回只在本机核对，不把令牌、主机指纹或整份环境贴回 Git。已联通时不再启动远程桌面。检查远端应用、进程优先使用 catalog 中专用工具；设备工具通过 `vibekits.simulator.call` 调用。

### 首次只读探测

以下在控制端本技能目录生成请求参数，不会执行远程指令。把输出 JSON 作为 `vibekits.simulator.ssh_exec` 的参数。Windows PowerShell 的 EncodedCommand 是 UTF-16LE Base64，不是加密，不放任何凭据。仅用于短小的已审只读命令，不能用来规避策略。

```sh
python3 -B - <<'PY'
import base64,json,pathlib
p=pathlib.Path('scripts/Inspect-Win58.ps1')
s=base64.b64encode(p.read_text(encoding='utf-8').encode('utf-16le')).decode()
print(json.dumps(dict(routingId='4240650696',command='powershell.exe -NoLogo -NoProfile -NonInteractive -EncodedCommand '+s)))
PY
```

核返回 ok、exitCode=0，解析 stdout 的 scope=inventory-only、workspace、freeBytes、exists、sample。currentSession 是探测进程的会话，不能当签名会话。进程列表只是有界抽样，还要核对本任务的旧 PID、出生时间、锁和结果文件。只读工具检查文件存在，未证明版本或证书可用。

长脚本用 `vibekits.simulator.upload_file` 按 catalog 传入本轮目录，比对控制端和返回路径的 SHA-256。用已批准的 PowerShell 完整路径 `-NoLogo -NoProfile -NonInteractive -File` 调用已审构建脚本，检查其原生退出码和终态。不要传入任意脚本给 GUI 启动器。长任务沿用已授权的有界 worker，SSH 超时先查原进程和回执，不重复派发、不另建计划任务、不更改执行策略。

## 2. 确定本轮输入

- 58 的 Windows 程序生成物使用 `D:\KEMI-Test` 下不重复的 runId（产品、版本、短 SHA、尝试号）。例如 `work\<runId>\source`、`work\<runId>\control`、`build\<runId>`、`results\<runId>`。首次创建要求目录不存在。复查已存在的目录必须先认领原事务。给所有控制文件、manifest、报告和截图加阶段与尝试号。路径禁止跳转链接和目录逃逸。
- 操作前读真实工作负载、D 盘及系统盘余量、物理内存、提交余量、Job 限制、并发编译和签名活动。结合最近同类峰值计算空间，包含源码、运行时、完整 Release、签名副本、存根、Setup 和回退文件。余量不足先清自有闲置生成物。不得抢占别人、清共享 SDK 或借系统盘。参看 [58 内存事故](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/incidents/WINDOWS58_NATIVE_6GIB_OOM_RECOVERY_20261117.md)。
- 在已授权的 Git 环境 git fetch origin main、git rev-parse origin/main、git ls-remote origin refs/heads/main，冻结完整提交与所有子项目版本。构建指定分支时记录其与 main 的差异。在 58 使用已有授权的独立干净检出；若没有仓库访问，控制端按该提交导出跟踪源码和逐文件清单，以 VibeKits 上传到 D 盘，校验归档哈希、解包路径、文件集、大小和摘要。Git archive 不会自动补齐子模块、LFS 或生成运行时，必须单独核验。禁止在同事工作树 clean/reset。
- 断点续传用已验证的源清单，只补不匹配项。批次可从每次最多 500 个文件开始，按命令实际耗时收窄。临时目录与目标同卷，跨卷不能依赖 rename。参考 [847 源码和缓存记录](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/WINDOWS847_TRACKED_SOURCE_20261105.md)、[WinError 17 修复](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/incidents/WINDOWS58_SOURCE_SYNC_WINERROR17_REPAIR_20261123.md)。
- 资格门禁在最新 main 的真实 Git 检出执行，不能拿只有 ZIP 的目录冒充仓库。每一阶段单独验，参数用本次真实会话，规则号以当前检查器为准。先 prebuild，签名前 presign，获准部署或发布时分别 predeploy、prepublish。

```sh
python3 -B tool/check_build_executor_qualification.py --repository "$PWD" \
  --session-name "$SESSION_NAME" --session-id "$SESSION_ID" \
  --phase prebuild --scope "$RUN_ID" --ack-rules 2026-10-23-v1
```

回执必须指向正确策略提交和当前阶段，ELIGIBLE 不能替代程序验收。其他产品按其仓库自己的门禁执行。

## 3. 58 工具定位与通用编译分支

以下 Windows 命令均放在本轮受控脚本中，用 PowerShell 7，工作目录为本轮源码根。先核真实路径、版本和 CPU 架构。示例路径来自 58 的某次探测，可以替换为受信清单中的等价路径；不能把找到某个 flutter.bat 当作版本已匹配。

```powershell
$ErrorActionPreference = 'Stop'
$Root = 'D:\KEMI-Test'
$Tools = Join-Path $Root 'tools'
$VS = 'D:\VSBuildTools'
$Py = 'D:\Python312\python.exe'
$Flutter = Join-Path $Tools 'flutter-3.41.9-clean\bin\flutter.bat'
$ISCC = Join-Path $Tools 'inno-setup\ISCC.exe'
$SignTool = 'C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\signtool.exe'
function Assert-StageExit([string]$Stage) {
    if ($LASTEXITCODE -ne 0) { throw "$Stage failed ($LASTEXITCODE)" }
}
```

调用方提供已核实的绝对路径 $Src、$Build、$Out 和 $Control，分别为源码、独立生成目录、私有证据目录和固定控制文件目录。父目录和写权限要在首次写入前确认，TEMP/TMP、依赖缓存、CARGO_TARGET_DIR 等按本轮路径和已核准缓存配置。只改当前进程环境。Visual Studio 环境用对应 VS2022 的 `Common7\Tools\VsDevCmd.bat -arch=x64 -host_arch=x64` 在同一个 cmd 进程中 call 后再启动 worker，子进程环境不会回写父 PowerShell。

**其他 Windows 程序**按项目实际构建系统选一条：CMake 用预设或 `cmake -S . -B <新目录> -G "Visual Studio 17 2022" -A x64`、`cmake --build <目录> --config Release`、`ctest --test-dir <目录> -C Release --output-on-failure`；.NET 按锁定 SDK 做 restore、test 和 `dotnet publish <项目> -c Release -r win-x64 -o <独立输出>`；Flutter 使用对应 SDK 和项目脚本。每步核原生退出码、输入版本、资源及最终入口，按本产品授权选择签名清单。不要套用 VibeKits 的 AppId、证书、relay、卸载器或版本规则。

## 4. VibeKits 专项

先运行 [Windows 源码门禁](https://github.com/caucy2026/vibekits/blob/main/tool/check_windows_clean_build_source.py)。冻结 pubspec.yaml、pubspec.lock、lib/app/app_version.dart、RustDesk 原生来源、产物清单和配套的集群定义。不得沿用未签名联调开关。按实际构建配置注入合法生产定义，不能在命令行或日志放入密钥。

```powershell
Set-Location -LiteralPath $Src
if ($env:VIBEKITS_ISOLATED_UNSIGNED_IPC) { throw '正式构建发现隔离开关，请核清环境与输入' }
& $Py -B tool/check_windows_clean_build_source.py $Src
Assert-StageExit 'clean input'
& $Flutter --version
Assert-StageExit 'Flutter SDK'
& $Flutter pub get --offline
Assert-StageExit 'locked packages'
```

依赖解析后比对锁文件，不得静默升级。复用核验过的 NuGet 展开缓存，分别隔离 WebView 与音频插件的 WIL 输出。libmpv、ANGLE、SQLite 归档要非空并核哈希。若有缺项查[冷缓存事故](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/incidents/WINDOWS2942_NUGET_COLD_CACHE_RECURRENCE_20261126.md)，不要直接反复全量重编。

**原生中继**：若输入清单已有相同来源与配置的已验证 relay，按任务要求复用或干净重编。$RustSource 与 $RustSha 属 RustDesk 仓库，禁止拿 Flutter 仓库 SHA 代替。核 KEMI_CLUSTER_MANIFEST、KEMI_CLUSTER_REGION_POLICY 和对应公钥来源，禁止打印值。按 [relay 入口](https://github.com/caucy2026/vibekits/blob/main/tool/prepare_rustdesk_harness_relay_windows.ps1)检查 LLVM、Cargo、vcpkg、VS、协议、AGPL 材料和来源。保留项目规定的 panic=unwind 等配置，不因 OOM 改生产参数。

```powershell
$native = @{
  RustDeskSource=$RustSource
  SourceRevision=$RustSha
  ToolsRoot=$Tools
  VisualStudioRoot=$VS
  CargoTargetDirectory=(Join-Path $Build 'cargo-target')
  Python=$Py
  CargoJobs=1
}
& ./tool/prepare_rustdesk_harness_relay_windows.ps1 @native
```

先按 [必备运行时检查器](https://github.com/caucy2026/vibekits/blob/main/tool/check_windows_required_runtime_inputs.py) 的 REQUIRED 清单补齐 7-Zip、ONNX 头文件、WinDivert、Harness、Node、Lark、Git 与 GitHub CLI、relay 及许可文件。使用项目冻结的生成入口和校验记录；不能从其他安装目录拼装 DLL。若包含可选运行时，两道校验同步启用相应参数。下例以标准完整运行时为基础。$BuildArgs 为经当前产品配置批准的参数数组，包含该版必需的 Dart defines，防止 GUI 与 relay 指向不同区域。不要从用户聊天直接拼接 shell 参数。

```powershell
& $Py -B tool/check_windows_required_runtime_inputs.py $Src
Assert-StageExit 'runtime inputs'
& $Flutter test --no-pub
Assert-StageExit 'tests'
& $Flutter build windows --release --no-pub @BuildArgs
Assert-StageExit 'Windows Release'
$Bundle = (Resolve-Path -LiteralPath 'build\windows\x64\runner\Release').Path
& ./tool/prepare_windows_crt.ps1 -BundlePath $Bundle -VisualStudioRoot $VS
& ./tool/verify_windows_crt.ps1 -BundlePath $Bundle
& ./tool/verify_windows_bundle.ps1 -BundlePath $Bundle -Configuration Release
$v = [Diagnostics.FileVersionInfo]::GetVersionInfo((Join-Path $Bundle 'vibekits.exe'))
$meta = Join-Path $Out 'version.json'
if (Test-Path -LiteralPath $meta) { throw '原事务已存在' }
@{fileVersion=$v.FileVersion; productVersion=$v.ProductVersion;
  numbers=@($v.FileMajorPart,$v.FileMinorPart,$v.FileBuildPart,$v.FilePrivatePart)
} | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath $meta -Encoding utf8
& $Py -B tool/verify_windows_release_version.py $Src $meta
Assert-StageExit 'version'
```

以上分段脚本的每个阶段还要核验项目成功回执。PowerShell 原生命令失败要立刻停止，不能把后一个命令的成功当作前一个成功。完整 Release 目录通过后才进入[硬件签名](sign.md)。
