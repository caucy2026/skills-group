# Windows Authenticode 签名与 Inno 装配

## 1. 在进入硬件认证前冻结输入

先读 [Windows Setup 约定](https://github.com/caucy2026/vibekits/blob/main/tool/windows-setup.md) 和 [中继签后清单事故](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/incidents/WINDOWS2891_POSTSIGN_RELAY_SIDECAR_20261119.md)。以下所有脚本都在 58 本机的本轮受管目录使用。不得将另一产品的公司证书、账号或历史授权带入该任务。不存在受信证书登记、正确令牌或签名授权时，只做准备和只读检查。

- 接续编译手册中的 $Src、$Bundle、$Out、$Control、$ISCC、$SignTool。签名控制脚本内以固定值重新绑定这些变量，不能依赖 SSH 会话环境继承。核本次 presign 资格、精确源码、主 EXE、完整目录、版本、文件数和哈希。长任务先确认原入口、进程出生时间、状态文件及退出码。不能重签已经完成的文件。
- 仓库中有[固定签名助手](https://github.com/caucy2026/vibekits/blob/main/tool/windows/main679-latest-main-20261015/Invoke-KemiAuthenticode656.ps1)。交接时该文件的 Git 原始字节 SHA-256 为 `42d2c66e70df618c9cfd7635b501fd456c0124184bd70582ed4d2d0e3bf1d840`，与控制端 kemi-windows-device-lab/scripts/Invoke-KemiAuthenticode.ps1 一致。先核实际版本及可信来源，包括换行转换。不得复用旧 656/679 的事务路径、版本、清单或证书。固定副本在 $Control 内，记录本次摘要。
- 用助手 `-Mode Inspect -SignToolPath $SignTool` 在目标交互用户上下文核对代码签名 EKU、有效期、可用私钥、时间戳能力和证书存储。只选本次授权的确切 40 位指纹，不能自动挑第一张。`/sha1` 用于找证书，文件和 RFC 3161 时间戳摘要都是 SHA-256。禁止 /a、导出私钥、保存 PIN、Session 0 软件密钥选项或关闭平台保护。
- 冻结完整文件清单，包含绝对规范 Path、Bytes、Sha256、签名前状态、签名者和处理分类。逐一识别 PE，含 EXE、DLL、.node、.pyd、辅助进程和驱动。确认主 EXE 与 relay 各一条。已符合预期的公司签名保留，微软、驱动和供应商文件按供应链证明保留并单独核验，不批量覆盖。未归属、签名错误、无来源或含歧义项目先隔离查清，不能一律重签。签名前清单只写一次，签后另存。
- $PreSign 为顶层 JSON 数组文件路径。每一行至少含 Path 和 Sha256，relay 的 Path 必须是最终打包目录中该文件的规范绝对路径。不能把短路径别名、相对路径或另一份 Release 写入原清单。控制目录、回执与备份不得位于载荷目录。保存清单 SHA-256，在登录桌面脚本再次核对。每批绑定确切文件、数量和顺序，重新校验输入字节、重复或越界路径、重解析点、增删文件和参数总长度。
- [报告路径函数](https://github.com/caucy2026/vibekits/blob/main/tool/windows/kemi_signing_report_path.ps1) 必须在签名前调用。先用同一 PowerShell 7 执行 [路径负控](https://github.com/caucy2026/vibekits/blob/main/tool/windows/test_kemi_signing_report_path.ps1)。固定单批输出到 `D:\KEMI-Test\results\<runId>\<phase>-<batch>.json`。预先检查父目录存在、可写、无链接且报告未存在。不要使用正斜杠或复用旧结果。
- 启动前做一次无签名自检：固定输入哈希、证书、批次、helper、SignTool、CMD 和启动器逐项读回；错误哈希、错误报告目录和已占用 run 必须在触碰令牌前失败。只传受控目录和已授权对象。

## 2. 固定入口与 PIN

**Session 0** 负责传输、哈希、预检和回读。**已登录交互会话**负责签名。实际活动会话号由当次进程与用户核验，不把 1 写成永久值。

1. 在受控目录准备固定的 `Sign-<run>-<phase>.ps1`、`Run-<run>-<phase>.cmd` 和专用 GUI 启动器。参考[已用过的 GUI 入口源码](https://github.com/caucy2026/vibekits/blob/main/tool/maintenance/windows835-20261103/LaunchSign835.cs)的结构，切勿运行其中旧路径。下例展示固定绑定方式。替换示例 run-001 和路径后再编译，命令行不得接受外部路径或脚本。

```csharp
using System.Diagnostics;
internal static class Launch {
  [System.STAThread]
  static void Main() {
    Process.Start(new ProcessStartInfo {
      FileName = @"D:\KEMI-Test\work\run-001\control\Run-run-001-inner.cmd",
      WorkingDirectory = @"D:\KEMI-Test\work\run-001\control",
      UseShellExecute = true,
      WindowStyle = ProcessWindowStyle.Minimized
    });
  }
}
```

使用已核验的 C# 工具链编译，例如在已加载 VS 环境中执行 `csc.exe /nologo /target:winexe /out:Launch-run-001-inner.exe Launch-run-001-inner.cs`。保存源码及 EXE 摘要。签名脚本一开始以 CreateNew 建事务占用文件，记录 PID、出生时间和会话，拒绝重入。CMD 使用固定的 PowerShell 7 和路径，保留退出码。日志目录应已创建，新尝试用新文件名。

```bat
@echo off
"C:\Program Files\PowerShell\7\pwsh.exe" -NoLogo -NoProfile -NonInteractive -File "%~dp0Sign-run-001-inner.ps1" > "D:\KEMI-Test\results\run-001\inner.log" 2>&1
set "rc=%ERRORLEVEL%"
> "D:\KEMI-Test\results\run-001\inner-exit.txt" echo %rc%
exit /b %rc%
```

2. 通过 VibeKits 调用 `vibekits.simulator.call`。对照本机 catalog 校验字段并替换本次固定目标。不得用 SSH、计划任务或任意命令启动器直接执行签名。

```json
{"routingId":"4240650696","toolId":"vibekits.device.app_control","arguments":{"action":"launch","target":"D:\\KEMI-Test\\work\\run-001\\control\\Launch-run-001-inner.exe"}}
```

3. 读同一事务状态，核验子进程属于已核对的活动桌面。若需要 PIN，核窗口所属、置前、在用户输入前只取一张可见窗口证据。若黑屏，用已授权的固定交互会话截图入口，仍无可见窗口则暂停该签名动作。只向持有人展示核验过的未输入窗口，提示本人在 58 上输入；不得在对话里提供、索取、键入或记录 PIN，输入过程中停止截图。
4. 每 2–3 秒只读本次小型状态与完成回执，保持同一事务至终态。窗口标题、进程消失、启动器退出 0 或 PIN 消失均不能代替结果。签名对话框取消或消失，先核进程树和已签字节，确证未继续且仍获授权时至多重试一次。不要自动重新弹框，不重复启动 SignTool。长时间无变化先查具体阻塞。

## 3. 每批签名和验签

以下是固定签名 PS1 内的调用段，不可从控制端当任意命令下发。$Batch 是按冻结清单核准的非空文件绝对路径数组，$FrozenCount、$Thumb、$ExpectedSession、$Report、$Helper、$Product 来自签前核实的固定输入，不能根据临时扫盘结果反推。使用批准的时间戳服务。报告不可写、候选字节变化、权限不符或证书不匹配必须提前终止。

```powershell
$ErrorActionPreference = 'Stop'
$session = [Diagnostics.Process]::GetCurrentProcess().SessionId
if ($session -eq 0 -or $session -ne $ExpectedSession) { throw 'DESKTOP_SESSION_MISMATCH' }
if ($Thumb -notmatch '^[0-9a-fA-F]{40}$') { throw 'SIGNER_REQUIRED' }
if ($FrozenCount -lt 1 -or @($Batch).Count -ne $FrozenCount) { throw 'BATCH_CHANGED' }
. (Join-Path $Src 'tool\windows\kemi_signing_report_path.ps1')
$reportPath = Resolve-KemiSigningReportPath -ReportPath $Report
if (Test-Path -LiteralPath $reportPath) { throw 'RECONCILE_EXISTING_RUN' }
& $Helper -Mode Sign -Path ([string[]]$Batch) -ExpectedFileCount $FrozenCount -ExpectedThumbprint $Thumb -Description $Product -SignToolPath $SignTool -ReportPath $reportPath
$proof = [IO.File]::ReadAllText($reportPath) | ConvertFrom-Json
if ($proof.Mode -ne 'Sign' -or $proof.SessionId -ne $session -or
    $proof.FileCount -ne $FrozenCount -or $proof.ValidCount -ne $FrozenCount -or
    @($proof.Files).Count -ne $FrozenCount) { throw 'SIGN_REPORT_MISMATCH' }
foreach ($file in $Batch) {
    $entry = @($proof.Files | Where-Object { $_.Path -eq $file })
    if ($entry.Count -ne 1 -or $entry[0].Valid -ne $true -or
        $entry[0].SignerThumbprint -ne $Thumb -or !$entry[0].TimestampSubject -or
        $entry[0].Sha256 -ne (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash) {
        throw 'POST_SIGN_BYTES_OR_IDENTITY'
    }
    & $SignTool verify /pa /all /v /tw $file
    if ($LASTEXITCODE -ne 0) { throw 'SIGNTOOL_VERIFY_FAILED' }
}
```

- 助手使用 CurrentUser 的 My、明确指纹、/fd SHA256、/tr 和 /td SHA256。最终单独执行 /pa /all /v /tw。检查嵌入证书、时间戳、签名链与签后文件摘要。若微软 Catalog 优先，保留原始结果并独立核实嵌入签名，不通过修改厂商签名、过滤报错或改写旧回执放行。
- 助手直接签名的扩展名限 .exe、.dll、.msi、.msix。仅在已批准工作流内按 [835 的短路径映射方法](https://github.com/caucy2026/vibekits/blob/main/tool/maintenance/windows835-20261103/Sign835-attempt2.ps1) 处理已确认属于本产品的 PE。对 .node 建 .dll 工作副本，对 Inno 的 .e32 存根建 .exe 副本；映射单独保存在载荷和存根目录之外。核签前副本与原件同哈希、签名后原件仍等于冻结输入，确认无并发修改后回填，核回填字节与已签副本完全相同，再验原路径。不要套用历史批量、旧硬编码路径或旧审批。内核驱动、非 PE、未知文件另按其产品规则，不能改扩展名强签。
- 多批向同一版本汇总。已签有效文件不再签，未签和未知逐件核账。报告缺失但文件已签时生成新的独立恢复验签报告，说明差异与来源，不能补造原始 PASS。普通 Windows 程序至此进入其项目的打包、最终验签流程。

## 4. VibeKits 专用三层签名

先签内层，逐件验签并冻结签后载荷。relay 的 PE 字节已改变。**必须先更新 sidecar，再做两次 Inno 装配**。不手改来源提交或来源指纹。下面示例在同一个受控工作目录执行，若分阶段启动需从同一份冻结事务恢复变量并复核摘要。

```powershell
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $Src
$relay = Join-Path $Bundle 'vibekits-harness-relay.exe'
$manifest = Join-Path $Bundle 'vibekits-harness-relay.json'
$relayHash = (Get-FileHash -LiteralPath $relay -Algorithm SHA256).Hash
if ($relayHash -ne $SignedRelayReceiptHash) { throw 'SIGNED_RELAY_RECEIPT_MISMATCH' }
$audit = @{
  BundlePath=$Bundle
  PreSignManifestPath=$PreSign
  ExpectedRelaySha256=$relayHash
  ExpectedSignerThumbprint=$Thumb
}
$check = & ./tool/verify_windows_relay_signed_manifest.ps1 @audit -UpdateManifest
if (!$check.ManifestMatchesFinalBytes) { throw 'RELAY_REFRESH_FAILED' }
$backup = "$manifest.before-sign-refresh.json"
if (Test-Path -LiteralPath $backup) {
    $dst = Join-Path $Out 'relay-before-sign-refresh.json'
    if (Test-Path -LiteralPath $dst) { throw 'RECONCILE_BACKUP' }
    $old = (Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash
    Move-Item -LiteralPath $backup -Destination $dst
    if ((Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash -ne $old) { throw 'BACKUP_CHANGED' }
}
$check = & ./tool/verify_windows_relay_signed_manifest.ps1 @audit
if (!$check.ManifestMatchesFinalBytes) { throw 'RELAY_AUDIT_FAILED' }
& ./tool/verify_windows_bundle.ps1 -BundlePath $Bundle -Configuration Release
```

**Inno 第一次**。$WebView 是已核验的微软签名 x64 离线安装包。$StubDir 为空或未创建、$SetupDir 为独立新输出目录，二者都在载荷外。核 Inno、语言、图标和 WebView 文件的来源与哈希。先预检再执行。

```powershell
$pack = $audit.Clone()
$pack.IsccPath = $ISCC
$pack.WebViewInstaller = $WebView
$pack.OutputDirectory = $SetupDir
$pack.SignedUninstallerDirectory = $StubDir
& ./tool/build_windows_setup.ps1 @pack -SignedUninstallerPhase Prepare -VerifyOnly
& ./tool/build_windows_setup.ps1 @pack -SignedUninstallerPhase Prepare
$stub = [IO.File]::ReadAllText((Join-Path $SetupDir 'package-stub.json')) | ConvertFrom-Json
if ($stub.phase -ne 'stub_ready' -or $stub.sha256 -ne (Get-FileHash -LiteralPath $stub.path -Algorithm SHA256).Hash) {
    throw 'UNINSTALLER_INPUT_CHANGED'
}
```

Prepare 的 Inno 内部退出码 2 **只有在包装脚本核实未生成 Setup、且只生成唯一正确存根时** 才是预期结果。读取 package-stub.json 和 UNINSTALLER_STUB_READY。不得把此规则用于普通编译错误、脚本退出或 Final。

**签卸载器**。按第 2、3 节签刚才唯一的存根，核回填和独立验签报告。存根目录不得残留副本、日志、临时文件。$SignedStubReceiptHash 从该项签后证明读取。不能把读取到的当前 hash 当成预期值。Final 前复核所有输入和快照一致。

```powershell
if ((Get-FileHash -LiteralPath $stub.path -Algorithm SHA256).Hash -ne $SignedStubReceiptHash) {
    throw 'UNINSTALLER_RECEIPT_MISMATCH'
}
$pack.ExpectedUninstallerSha256 = $SignedStubReceiptHash
& ./tool/build_windows_setup.ps1 @pack -SignedUninstallerPhase Final -VerifyOnly
& ./tool/build_windows_setup.ps1 @pack -SignedUninstallerPhase Final
```

**签最终 Setup**。只选本次 SETUP_BUILD_PASS 指向的 `VibeKits-<version>-windows-x64-Setup.exe`。记录外层签前哈希，按第 2、3 节再签验。构建时的 .sha256 和 .build.json 是签前记录，签名后重新生成独立的最终交付摘要，不能拿旧哈希当发布哈希。完成[验收和清场](acceptance.md)。
