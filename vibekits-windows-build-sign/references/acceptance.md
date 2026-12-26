# 交付、续查和清理

## 接手时先问证据

|现象|先核对|恢复动作|
|---|---|---|
|58 连不上或设备不匹配|仿真 ID、原主机指纹、许可、现有转发和工具状态|只恢复同一受信目标。不能从当前返回值自建信任。已授权恢复可用原通道，恢复后回仿真复测|
|command_requires_uploaded_script|仿真对命令长度和资源的限制|不要切小片、大量内联、换执行策略或绕过拒绝。按 upload_file 契约走已核准文件传输，只有 localPath 参数的实现由工具分配远端位置，不能假定是 D 盘。先确认接收落点符合本机规定；若不符合，使用获准的 D 盘传输方式或在控制端做静态核验。回读实际路径和 SHA 后再运行获准文件|
|PowerShell 5.1 内存膨胀|只读取本轮受限大小的文件和标量|用 [有界报告读取](https://github.com/caucy2026/vibekits/blob/main/tool/windows/Read-SigningSummaryBounded.ps1) 处理兼容的 summary.json；只使用真实报告目录，不把整个 Get-Content、Process 或 Provider 对象嵌入 ConvertTo-Json。见[事故](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/incidents/WINDOWS58_POWERSHELL_PROVIDER_EXPANSION_RECURRENCE_20261122.md)|
|构建或上传超时|原 PID、创建时间、子进程、阶段、终态、清单差异|仍运行就续读，失败后只补缺失输入。不对共享目录递归扫描、不重复投递 worker|
|内存不足、NuGet 或 CMake 失败|提交余量、Job 限制、原生来源和 SHA、包展开缓存、libmpv 与 WIL|保留已验输入，修正具体依赖；不要固定复用旧 6 GiB 限制或未经资源评估提高预算|
|签名窗口未出现|当前用户、Session、进程树、证书 EKU、私钥可用性、已有签名和状态文件|确保通过固定 GUI 入口；出现 PIN 时由持有人在 Windows 输入。没有看到 PIN 也可能已缓存认证，先查终态|
|签完却无报告|核签名进程终态、最终实际文件、短路径副本、报告路径和时间戳|先独立逐件校验。不得把已有完整签名再签一遍。路径事故见[Windows 841](https://github.com/caucy2026/vibekits/blob/main/docs/acceptance/incidents/WINDOWS841_REPORT_PATH_RECURRENCE_20261105.md)|
|relay 哈希不符|比较签前清单、签后报告、sidecar 的 preSignBinarySha256、sha256 和来源|核实签名改变了字节，按签名手册刷新；有额外变化时拒绝装配，不能直接改 JSON|
|Inno Prepare 返回 2|package-stub.json、唯一存根、未产生完整 Setup|仅此受管阶段接受预期返回；Final 必须为 0。失败后核是否已有 Setup，禁止覆盖未知制品|

## 最终验收

1. 逐文件核签前冻结集合与签后集合，检查缺失、意外新增、重复、供应商签名与来源。总部件数按不重叠分类对账。只允许预期的签名变化和已验证的 sidecar 刷新。实际安装主程序、relay 需独立核签。
2. 每个 Sign 批次报告在受控 Windows 主机使用助手原始报告核身份、哈希、时间戳、数量、退出码。可把本轮授权清单和报告放在同一受控机器，离线核对字段。不要把原始证书信息或内部路径提交仓库。清单必须在签署前独立冻结，expectedSession 取验证过的交互会话。下例为结构示意，示例值不能签名。

```json
{"expectedSession":1,"thumbprint":"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA","paths":["D:\\KEMI-Test\\work\\example\\one.exe"]}
```

```sh
python3 -B scripts/check_skill.py --expected expected.json --report batch.json
```

此命令核单批报告内部一致性，仅作辅助。单独核验报告创建时间、来源进程和 runId；在原机用 Get-FileHash、Get-AuthenticodeSignature、SignTool verify /pa /all /v /tw 对照真实签后文件，不把 JSON 内容当密码学验签。短路径签名还要核实际目标与别名映射。单批通过不等于全部交付。

3. 交付最终文件名、版本、签后字节数与 SHA-256、源提交和工具版本、内层/存根/外层各阶段结果。通过仿真 download_file 取回已授权制品后再测本地大小与 SHA-256。若仅签名，报告安装、覆盖、回滚、业务和商城均未执行。
4. 若另外获准安装，先核同机可用的精确旧包、用户数据保护和独立恢复通道。尤其 58 自己运行 VibeKits 时，不能只依赖即将被替换的一个入口。读 [安装生命周期脚本](https://github.com/caucy2026/vibekits/blob/main/tool/test_windows_setup_lifecycle.ps1) 的参数和影响，先隔离测试。正式应用从托盘正常退出，保留 AppId、原安装路径、账号、设备凭据、权限。复核实际运行 EXE 路径、版本、签名、主窗口、登录、relay、真实工具与原连接。任何原入口失效立即回退并实测恢复，暂停扩大部署。
5. 清场前确认事务已结束，登记旧包保留理由和范围。按本机规则只清本轮不再引用的可再生成物，核文件数、字节及卷清理前后实测值。保留源码、材料、原证据和最新可交付包。普通日志与截图原始临时数据最长 24 小时，错误警告最多 7 天。收回自有采集器和本次新建的临时连接，借用的连接保留。

## 交付记录模板

```text
会话名和 ID / runId / 时间及时区 / 用户要求范围
设备与受信记录匹配结论 / 控制端和活动桌面会话 / 在用任务
仓库和完整提交 / 原生来源提交 / 配置与依赖来源摘要
D 盘与内存准入 / 工具版本 / 清单摘要 / 受控构建退出码
Release 与版本、协议、CRT 核验
内层总数、已有效、供应商、待签、实签、失败、待核
relay 签前、签后和签后 manifest 摘要 / 存根签前与签后证明
最终文件、字节、签后摘要 / 时间戳 / 全量独立验签 / 下载回读
首败、重试原因、回滚、原工作入口恢复 / 未执行项
清理目录、文件数、逻辑字节、卷余量前后与保留项
```
