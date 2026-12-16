# =====================================================================
# 一键启动本地环境：MySQL -> FastAPI -> 打开浏览器
# ---------------------------------------------------------------------
# 为什么需要这个脚本？
#   之前要分两个窗口：先 start_mysql.cmd，再 start_api.cmd。
#   如果忘了先起 MySQL，API 会直接启动失败（只提示 "Check that MySQL is running"）。
#   这个脚本按顺序检查、拉起、等待就绪，任何一步失败都会指出是哪一步。
#
# 用法：
#   双击 start_all.cmd，或  powershell -ExecutionPolicy Bypass -File .\start_all.ps1
#   加 -NoBrowser 只起服务、不开浏览器。
# 停止：
#   MySQL 与 API 各自在独立窗口运行，关掉对应窗口即可（或在该窗口按 Ctrl+C）。
# =====================================================================

param([switch]$NoBrowser)

$projectRoot = $PSScriptRoot

function Test-PortOpen {
    param([int]$Port)
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $client.Connect('127.0.0.1', $Port)
        $client.Close()
        return $true
    } catch {
        return $false
    }
}

# ---- 1/3 MySQL ----
if (Test-PortOpen -Port 3306) {
    Write-Host '[1/3] MySQL 已在运行（3306）' -ForegroundColor Green
} else {
    Write-Host '[1/3] 启动 MySQL ...' -ForegroundColor Cyan
    Start-Process -FilePath 'cmd.exe' -ArgumentList '/c start_mysql.cmd' -WorkingDirectory $projectRoot

    $ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 2
        if (Test-PortOpen -Port 3306) { $ready = $true; break }
    }
    if (-not $ready) {
        Write-Host '[FAILED] MySQL 120 秒内未就绪：查看 ..\mysql_data\mysql-error.log' -ForegroundColor Red
        exit 1
    }
    Write-Host '      MySQL 已就绪' -ForegroundColor Green
}

# ---- 2/3 FastAPI ----
$apiReady = $false
try {
    $resp = Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 3
    $apiReady = ($resp.status -eq 'ok')
} catch { }

if ($apiReady) {
    Write-Host '[2/3] API 已在运行（8000）' -ForegroundColor Green
} else {
    Write-Host '[2/3] 启动 FastAPI ...' -ForegroundColor Cyan
    Start-Process -FilePath 'cmd.exe' -ArgumentList '/c start_api.cmd' -WorkingDirectory $projectRoot

    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 2
        try {
            $resp = Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 3
            if ($resp.status -eq 'ok') { $apiReady = $true; break }
        } catch { }
    }
    if (-not $apiReady) {
        Write-Host '[FAILED] API 120 秒内未就绪：查看 API 窗口里的报错' -ForegroundColor Red
        exit 1
    }
    Write-Host '      API 已就绪' -ForegroundColor Green
}

# ---- 3/3 浏览器 ----
if ($NoBrowser) {
    Write-Host '[3/3] 跳过打开浏览器（-NoBrowser）' -ForegroundColor DarkGray
} else {
    Write-Host '[3/3] 打开浏览器 ...' -ForegroundColor Cyan
    Start-Process 'http://127.0.0.1:8000'
}

Write-Host 'Ready: http://127.0.0.1:8000' -ForegroundColor Green
