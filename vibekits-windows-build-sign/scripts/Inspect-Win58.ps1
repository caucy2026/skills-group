# Read only. No certificate enumeration, recursive scans or build/sign launch.
$ErrorActionPreference = 'Stop'
$root = 'D:\KEMI-Test'
$tools = Join-Path $root 'tools'
$kit = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
$files = [ordered]@{
    git = 'D:\Git\bin\git.exe'
    python = 'D:\Python312\python.exe'
    pwsh = 'C:\Program Files\PowerShell\7\pwsh.exe'
    vs = 'D:\VSBuildTools\Common7\Tools\VsDevCmd.bat'
    flutterCandidate = Join-Path $tools 'flutter-3.41.9-clean\bin\flutter.bat'
    cargo = Join-Path $tools 'cargo-home-rustdesk\bin\cargo.exe'
    iscc = Join-Path $tools 'inno-setup\ISCC.exe'
    signtoolCandidate = Join-Path $kit '10.0.26100.0\x64\signtool.exe'
}
$exists = [ordered]@{}
foreach ($key in $files.Keys) { $exists[$key] = [IO.File]::Exists($files[$key]) }
$drive = [IO.DriveInfo]::new('D')
$tasks = @(Get-Process -Name @('explorer','msbuild','cargo','rustc','link','ISCC','signtool') -ErrorAction SilentlyContinue |
    Select-Object -First 24 | ForEach-Object {
        [ordered]@{name=[string]$_.ProcessName; pid=[int]$_.Id; session=[int]$_.SessionId}
    })
[ordered]@{
    scope='inventory-only'
    currentSession=[int][Diagnostics.Process]::GetCurrentProcess().SessionId
    workspace=[IO.Directory]::Exists($root)
    freeBytes=[long]$drive.AvailableFreeSpace
    exists=$exists
    sample=$tasks
} | ConvertTo-Json -Compress -Depth 4
