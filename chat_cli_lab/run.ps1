param(
    [ValidateSet('offline','live')][string]$Mode = 'offline',
    [Parameter(ValueFromRemainingArguments=$true)][string[]]$CliArgs
)
$ErrorActionPreference = 'Stop'
$scriptPath = Join-Path $PSScriptRoot 'main.py'
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCommand) {
    $pythonPath = $pythonCommand.Source
} else {
    $pythonPath = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
}
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Không tìm thấy Python 3.10+. Hãy cài Python hoặc kích hoạt môi trường Python trước khi chạy.'
}
$env:PYTHONUTF8 = '1'
& $pythonPath $scriptPath --mode $Mode @CliArgs
exit $LASTEXITCODE
