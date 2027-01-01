@echo off
setlocal
cd /d "%~dp0"
if not exist "pyproject.toml" (
    echo Extraia a pasta inteira do ZIP primeiro e abra o Instalar.cmd de la.
    echo Extract the whole ZIP first, then open Instalar.cmd from the extracted folder.
    pause
    exit /b 1
)
(type nul > "gravar.tmp") 2>nul
if not exist "gravar.tmp" (
    echo Esta pasta nao deixa gravar. Mova a pasta inteira para Documentos e abra o Instalar.cmd de la.
    echo This folder is read-only. Move the whole folder to Documents and open Instalar.cmd from there.
    if "%~1"=="" pause
    exit /b 1
)
del "gravar.tmp"
set "UV="
if exist "ferramentas\uv.exe" set "UV=ferramentas\uv.exe"
if not defined UV where uv.exe >nul 2>nul && set "UV=uv.exe"
if not defined UV if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe" set "UV=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
if not defined UV call :baixar_uv
if not defined UV goto :falhou
echo Preparando. So demora na primeira vez...
echo Setting up. Only slow the first time...
"%UV%" sync --frozen --no-build --no-dev --inexact
if errorlevel 1 goto :falhou
if "%~1"=="" (
    rem A janela nao tem console: um erro ao carregar sumiria sem aviso.
    ".venv\Scripts\python.exe" -c "import janela_instalar"
    if errorlevel 1 goto :falhou
    start "" ".venv\Scripts\pythonw.exe" janela_instalar.py
    exit /b 0
)
".venv\Scripts\python.exe" instalar.py %*
exit /b %errorlevel%

:baixar_uv
rem Versao fixa do uv, conferida pelo hash. Fica so nesta pasta. O uv.exe so aparece inteiro: fechar no meio nao estraga.
rem Sem limpar PSModulePath, quem abre pelo PowerShell 7 fica sem o Get-FileHash do 5.1.
set "PSModulePath="
set "UV_URL=https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip"
set "UV_SHA=4599E5FCAB7F4EB1C1524C2EAD0A95F825971B5D32015CDC22477193B4B7E27F"
echo Baixando o uv, que prepara o Python deste programa: 16 MB, github.com/astral-sh/uv
echo Downloading uv, which sets up Python for this program: 16 MB, github.com/astral-sh/uv
if not exist "ferramentas" mkdir "ferramentas"
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; $z='ferramentas\uv.zip'; try { Invoke-WebRequest -UseBasicParsing $env:UV_URL -OutFile $z; if ((Get-FileHash $z -Algorithm SHA256).Hash -ne $env:UV_SHA) { Write-Host 'SHA-256 diferente / mismatch'; exit 1 }; Expand-Archive $z 'ferramentas\novo' -Force; Move-Item 'ferramentas\novo\uv.exe' 'ferramentas\uv.exe' -Force } catch { Write-Host $_.Exception.Message; exit 1 } finally { foreach ($x in $z, 'ferramentas\novo') { if (Test-Path $x) { Remove-Item $x -Recurse } } }"
if not errorlevel 1 if exist "ferramentas\uv.exe" set "UV=ferramentas\uv.exe"
exit /b 0

:falhou
echo Nao consegui preparar o programa. Confira a internet e o espaco no disco, e abra o Instalar.cmd de novo.
echo Setup failed. Check the internet and the disk space, then open Instalar.cmd again.
if "%~1"=="" pause
exit /b 1
