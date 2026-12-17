$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Iniciando ClipForge AI..." -ForegroundColor Cyan

$Backend = Start-Process -FilePath "$Root\.venv312\Scripts\uvicorn.exe" `
    -ArgumentList "backend.api.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $Root -PassThru

$Frontend = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory "$Root\frontend" -PassThru

Write-Host ""
Write-Host "  Backend API : http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "  Frontend UI : http://127.0.0.1:5173" -ForegroundColor Green
Write-Host ""
Write-Host "Pressione Ctrl+C para encerrar ambos os servidores." -ForegroundColor Yellow

try {
    Wait-Process -Id $Backend.Id, $Frontend.Id
} finally {
    if (!$Backend.HasExited) { Stop-Process -Id $Backend.Id -Force }
    if (!$Frontend.HasExited) { Stop-Process -Id $Frontend.Id -Force }
}
