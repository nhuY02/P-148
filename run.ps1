[CmdletBinding()]
param(
    [switch]$Stop
)

$ErrorActionPreference = "Stop"
$repoRoot = $PSScriptRoot
$frontendRoot = Join-Path $repoRoot "frontend"
$envFile = Join-Path $repoRoot ".env"
$dockerConfigDir = Join-Path $env:TEMP "xex-local-docker-config"
$originalBackendHostPort = $env:BACKEND_HOST_PORT

$dockerCommand = Get-Command docker -ErrorAction SilentlyContinue
if (-not $dockerCommand) {
    $dockerFallback = Join-Path $env:ProgramFiles "Docker\Docker\resources\bin\docker.exe"
    if (Test-Path -LiteralPath $dockerFallback) {
        $dockerPath = $dockerFallback
    }
    else {
        throw "Không tìm thấy Docker. Cài/mở Docker Desktop rồi chạy lại."
    }
}
else {
    $dockerPath = $dockerCommand.Source
}

$pnpmCommand = Get-Command pnpm -ErrorAction SilentlyContinue
$corepackCommand = Get-Command corepack -ErrorAction SilentlyContinue
if (-not $pnpmCommand -and -not $corepackCommand) {
    throw "Không tìm thấy pnpm/Corepack. Cài Node.js LTS có Corepack rồi chạy lại."
}

function Invoke-Compose {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
    & $script:dockerPath compose @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose $($Arguments -join ' ') thất bại (exit $LASTEXITCODE)."
    }
}

function Invoke-Pnpm {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
    if ($script:pnpmCommand) {
        & $script:pnpmCommand.Source @Arguments
    }
    else {
        & $script:corepackCommand.Source pnpm @Arguments
    }
    if ($LASTEXITCODE -ne 0) {
        throw "pnpm $($Arguments -join ' ') thất bại (exit $LASTEXITCODE)."
    }
}

Push-Location $repoRoot
$originalDockerConfig = $env:DOCKER_CONFIG
try {
    # Avoid depending on Docker Desktop's credential helper for public base images.
    # Use a minimal config only for this process; preserve the user's own config.
    New-Item -ItemType Directory -Path $dockerConfigDir -Force | Out-Null
    [System.IO.File]::WriteAllText((Join-Path $dockerConfigDir "config.json"), "{}")
    $env:DOCKER_CONFIG = $dockerConfigDir

    & $dockerPath compose version | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Docker Compose plugin chưa sẵn sàng. Mở/cập nhật Docker Desktop rồi chạy lại."
    }

    Write-Host "Kiểm tra kết nối tới Docker Engine..."
    & $dockerPath version
    if ($LASTEXITCODE -ne 0) {
        $apiOverride = if ($env:DOCKER_API_VERSION) { " DOCKER_API_VERSION đang bị đặt thành $env:DOCKER_API_VERSION; kiểm tra và bỏ override trong PowerShell nếu không chủ ý dùng." } else { "" }
        throw "Không kết nối được Docker Engine. Mở Docker Desktop, chờ Engine khởi động, rồi chạy & '$dockerPath' version và xác nhận có phần Server.$apiOverride"
    }

    if ($Stop) {
        Invoke-Compose down
        $existingPort3000 = Get-NetTCPConnection -State Listen -LocalPort 3000 -ErrorAction SilentlyContinue
        if ($existingPort3000) {
            $stalePids = $existingPort3000 | Select-Object -ExpandProperty OwningProcess -Unique
            foreach ($procId in $stalePids) {
                if ($procId -gt 0) {
                    Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
                }
            }
        }
        Write-Host "Đã dừng frontend stack backend/PostgreSQL; volume PostgreSQL vẫn được giữ."
        return
    }

    if (Test-Path -LiteralPath $envFile) {
        Write-Host "Giữ nguyên .env hiện có (không đọc hoặc in nội dung)."
    }
    else {
        $localDefaults = @"
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.vilao.ai/v1
APP_ENV=development
APP_PORT=8000
APP_HOST=0.0.0.0
CORS_ORIGINS=http://localhost:3000
LOG_LEVEL=INFO
"@
        $utf8NoBom = New-Object System.Text.UTF8Encoding $false
        [System.IO.File]::WriteAllText($envFile, $localDefaults, $utf8NoBom)
        Write-Host "Đã tạo .env development tối thiểu, không có khóa dịch vụ."
    }

    # Write-Host "Cài/đồng bộ dependency frontend theo pnpm-lock.yaml..."
    # Push-Location $frontendRoot
    # try {
    #     Invoke-Pnpm install --frozen-lockfile
    # } finally {
    #     Pop-Location
    # }
    if (-not (Test-Path -LiteralPath (Join-Path $frontendRoot "node_modules"))) {
        Write-Host "Chưa có node_modules. Cài dependency frontend..."
        Push-Location $frontendRoot
        try {
            Invoke-Pnpm install --frozen-lockfile
        }
        finally {
            Pop-Location
        }
    }
    else {
        Write-Host "node_modules đã tồn tại. Bỏ qua pnpm install."
    }

    $backendHostPort = 8000
    while (Get-NetTCPConnection -State Listen -LocalPort $backendHostPort -ErrorAction SilentlyContinue) {
        $backendHostPort++
    }
    $env:BACKEND_HOST_PORT = "$backendHostPort"

    Write-Host "Build và khởi động PostgreSQL cùng backend..."
    Invoke-Compose up --detach --build postgres backend

    Write-Host "Chờ backend sẵn sàng..."
    $ready = $false
    $deadline = (Get-Date).AddSeconds(120)
    while ((Get-Date) -lt $deadline) {
        try {
            $health = Invoke-RestMethod -Uri "http://localhost:$backendHostPort/health" -TimeoutSec 3
            if ($health.status -eq "ok") {
                $ready = $true
                break
            }
        }
        catch {
            Start-Sleep -Seconds 2
        }
    }
    if (-not $ready) {
        Invoke-Compose ps
        throw "Backend chưa sẵn sàng trong 120 giây. Xem trạng thái container ở trên rồi thử lại."
    }

    $env:NEXT_PUBLIC_API_BASE_URL = "http://localhost:$backendHostPort"
    Write-Host "Backend đã sẵn sàng. Frontend: http://localhost:3000 | Swagger: http://localhost:$backendHostPort/docs"
    # Dọn dẹp tiến trình cũ đang chiếm port 3000 nếu có
    $existingPort3000 = Get-NetTCPConnection -State Listen -LocalPort 3000 -ErrorAction SilentlyContinue
    if ($existingPort3000) {
        $stalePids = $existingPort3000 | Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($procId in $stalePids) {
            if ($procId -gt 0) {
                Write-Host "Phát hiện port 3000 đang bị chiếm bởi tiến trình (PID $procId). Đang tự động giải phóng..."
                Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
            }
        }
        Start-Sleep -Seconds 1
    }

    Push-Location $frontendRoot
    try {
        Invoke-Pnpm dev --port 3000
    }
    finally {
        Pop-Location
    }
}
finally {
    if ($null -eq $originalDockerConfig) {
        Remove-Item Env:\DOCKER_CONFIG -ErrorAction SilentlyContinue
    }
    else {
        $env:DOCKER_CONFIG = $originalDockerConfig
    }
    if ($null -eq $originalBackendHostPort) {
        Remove-Item Env:\BACKEND_HOST_PORT -ErrorAction SilentlyContinue
    }
    else {
        $env:BACKEND_HOST_PORT = $originalBackendHostPort
    }
    Pop-Location
}
