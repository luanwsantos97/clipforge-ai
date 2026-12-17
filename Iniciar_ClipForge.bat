@echo off
chcp 65001 >nul
title ClipForge AI Studio v2.0 - Servidor Local
cd /d "%~dp0"

set "UVICORN_EXE="
if exist ".venv312\Scripts\uvicorn.exe" set "UVICORN_EXE=.venv312\Scripts\uvicorn.exe"
if "%UVICORN_EXE%"=="" if exist ".venv\Scripts\uvicorn.exe" set "UVICORN_EXE=.venv\Scripts\uvicorn.exe"

if "%UVICORN_EXE%"=="" goto :no_venv

if exist "frontend\dist\index.html" goto :start_server
echo [INFO] Compilando interface pela primeira vez...
where npm >nul 2>&1
if errorlevel 1 goto :start_server
pushd frontend
if not exist "node_modules" call npm install
call npm run build
popd

:start_server
echo ========================================================
echo   ClipForge AI Studio v2.0
echo   Abrindo automaticamente em: http://127.0.0.1:8000
echo   Mantenha esta janela aberta enquanto usa o app.
echo ========================================================
echo.

start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for ($i=0; $i -lt 40; $i++) { try { $r = Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8000/api/health' -TimeoutSec 2; if ($r.StatusCode -eq 200) { Start-Process 'http://127.0.0.1:8000'; break } } catch {}; Start-Sleep -Milliseconds 500 }"

"%UVICORN_EXE%" backend.api.main:app --host 127.0.0.1 --port 8000
pause
exit /b 0

:no_venv
echo [ERRO] Ambiente Python virtual nao encontrado.
echo Execute o ClipForge_Instalador.exe para instalar todos os requisitos automaticamente.
echo.
pause
exit /b 1
