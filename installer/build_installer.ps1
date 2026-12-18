$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (!(Test-Path $Csc)) {
    throw "Compilador C# (.NET Framework 4) não encontrado em $Csc"
}

$OutDir = Join-Path $Root "dist_release"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$OutExe = Join-Path $OutDir "ClipForge_Instalador.exe"
$Src = Join-Path $PSScriptRoot "ClipForgeInstaller.cs"

Write-Host "Compilando $OutExe..." -ForegroundColor Cyan
& $Csc /nologo /optimize+ /target:exe /platform:anycpu `
    /r:System.IO.Compression.dll `
    /r:System.IO.Compression.FileSystem.dll `
    /out:$OutExe $Src

if (!(Test-Path $OutExe)) { throw "Falha ao compilar ClipForge_Instalador.exe" }
Write-Host "OK: $OutExe ($((Get-Item $OutExe).Length) bytes)" -ForegroundColor Green

# Compila o gerenciador de bandeja do Windows (ClipForge_Tray.exe — ícone perto do relógio!)
$TraySrc = Join-Path $PSScriptRoot "ClipForgeTray.cs"
$TrayRootExe = Join-Path $Root "ClipForge_Tray.exe"
$TrayDistExe = Join-Path $OutDir "ClipForge_Tray.exe"
if (Test-Path $TraySrc) {
    Write-Host "Compilando $TrayRootExe..." -ForegroundColor Cyan
    & $Csc /nologo /optimize+ /target:winexe /platform:anycpu `
        /r:System.Windows.Forms.dll `
        /r:System.Drawing.dll `
        /out:$TrayRootExe $TraySrc
    if (!(Test-Path $TrayRootExe)) { throw "Falha ao compilar ClipForge_Tray.exe" }
    Copy-Item $TrayRootExe $TrayDistExe -Force
    Write-Host "OK: $TrayRootExe ($((Get-Item $TrayRootExe).Length) bytes)" -ForegroundColor Green
}

# Empacota frontend/dist pronto para o instalador baixar em 1 segundo (dispensa Node.js no PC do usuário!)
$DistDir = Join-Path $Root "frontend\dist"
if (Test-Path (Join-Path $DistDir "index.html")) {
    $DistZip = Join-Path $OutDir "clipforge-frontend-dist.zip"
    if (Test-Path $DistZip) { Remove-Item $DistZip -Force }
    Compress-Archive -Path "$DistDir\*" -DestinationPath $DistZip -Force
    Write-Host "OK: $DistZip ($((Get-Item $DistZip).Length) bytes)" -ForegroundColor Green
}
