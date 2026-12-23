# Windows PowerShell 5.1+ / PowerShell 7. No client or account changes.
[CmdletBinding()]
param([string]$DraftRoot,[switch]$InstallTools,[switch]$CheckOnly,[switch]$Demo)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$rt = Join-Path $HOME '.dsh\koubo-runtime'
$config = Join-Path $rt 'local.json'
$python = Join-Path $rt 'env\Scripts\python.exe'
function Invoke-KouboChecked([string]$Program,[string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed ($LASTEXITCODE)" }
}
function Install-KouboTool([string]$Id) {
    if (!$InstallTools -or $CheckOnly -or !(Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        throw "Missing $Id. Install via winget or rerun setup with -InstallTools."
    }
    Invoke-KouboChecked winget.exe @('install','--id',$Id,'-e','--source','winget','--scope','user','--silent','--disable-interactivity','--accept-package-agreements','--accept-source-agreements')
    $env:Path = "$env:Path;$env:LOCALAPPDATA\Microsoft\WinGet\Links;$env:LOCALAPPDATA\Programs\Python\Python312"
}
if (Test-Path -LiteralPath $config) {
    $cfg=Get-Content -LiteralPath $config -Raw -Encoding UTF8 | ConvertFrom-Json
    $python=$cfg.python
    if (!(Test-Path -LiteralPath $python)) {throw 'Configured python missing. Preserve local.json and repair its python path.'}
}
if (!$CheckOnly) {
    if (!(Get-Command ffmpeg.exe -ErrorAction SilentlyContinue) -or !(Get-Command ffprobe.exe -ErrorAction SilentlyContinue)) {
        Install-KouboTool 'Gyan.FFmpeg'
    }
    if (!(Test-Path -LiteralPath $python)) {
        $base=$null
        foreach ($exe in @('py.exe','python.exe',"$env:LOCALAPPDATA\Programs\Python\Python312\python.exe")) {
            $resolved=Get-Command $exe -ErrorAction SilentlyContinue
            if (!$resolved -or $resolved.Source -like '*\WindowsApps\*') {continue}
            $opt=@()
            if ($exe -eq 'py.exe') {$opt=@('-3.12')}
            $candidate=& $exe @opt -c 'import sys;print(sys.executable if sys.version_info[:2]==(3,12) else str())' 2>$null
            if ($candidate -and $LASTEXITCODE -eq 0) {$base=$candidate;break}
        }
        if (!$base) {
            Install-KouboTool 'Python.Python.3.12'
            $base="$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
        }
        Invoke-KouboChecked $base @('-m','venv',"$rt\env")
    }
    if (!(Test-Path -LiteralPath $config)) {
        if (!$DraftRoot) {
            $index="$env:LOCALAPPDATA\JianyingPro\User Data\Projects\com.lveditor.draft\root_meta_info.json"
            if (Test-Path -LiteralPath $index) {
                $info=Get-Content -LiteralPath $index -Raw -Encoding UTF8 | ConvertFrom-Json
                $roots=@($info.all_draft_store | ForEach-Object {$_.draft_root_path} | Where-Object {$_ -and (Test-Path -LiteralPath $_ -PathType Container)} | Sort-Object -Unique)
                if ($roots.Count -eq 1) {$DraftRoot=$roots[0]}
            }
        }
        if (!$DraftRoot) {throw 'Open Jianying and rerun with -DraftRoot pointing at its existing local draft folder.'}
        Invoke-KouboChecked $python @("$PSScriptRoot\configure.py",'--root',$DraftRoot)
    }
    & $python "$PSScriptRoot\doctor.py" --packages-only
    if ($LASTEXITCODE -ne 0) {
        Invoke-KouboChecked $python @('-c','import sys;assert sys.prefix!=sys.base_prefix')
        & $python -m pip --version
        if ($LASTEXITCODE -ne 0) {Invoke-KouboChecked $python @('-m','ensurepip')}
        Invoke-KouboChecked $python @('-m','pip','install','-r',"$PSScriptRoot\..\requirements.txt")
    }
    Invoke-KouboChecked $python @("$PSScriptRoot\assets_setup.py")
}
Invoke-KouboChecked $python @("$PSScriptRoot\doctor.py")
if ($Demo) {Invoke-KouboChecked $python @("$PSScriptRoot\..\tests\smoke.py")}
