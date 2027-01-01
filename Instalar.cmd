@echo off
setlocal
cd /d "%~dp0"
if not exist "pyproject.toml" (
    echo Extraia a pasta inteira do ZIP primeiro e abra o Instalar.cmd de la.
    echo Extract the whole ZIP first, then open Instalar.cmd from the extracted folder.
    pause
    exit /b 1
)
set "UV="
if exist "ferramentas\uv.exe" set "UV=ferramentas\uv.exe"
if not defined UV for /f "delims=" %%U in ('where uv.exe 2^>nul') do if not defined UV set "UV=%%U"
if not defined UV if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe" set "UV=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
if not defined UV call :baixar_uv
if not defined UV goto :falhou
echo Preparando. So demora na primeira vez...
echo Setting up. Only slow the first time...
"%UV%" sync --frozen --no-build --no-dev --inexact
if errorlevel 1 goto :falhou
if "%~1"=="" (
    start "" ".venv\Scripts\pythonw.exe" janela_instalar.py
    exit /b 0
)
".venv\Scripts\python.exe" instalar.py %*
exit /b %errorlevel%

:baixar_uv
rem Versao fixa do uv, conferida pelo hash. Fica so nesta pasta.
set "UV_URL=https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip"
set "UV_SHA=4599E5FCAB7F4EB1C1524C2EAD0A95F825971B5D32015CDC22477193B4B7E27F"
echo Baixando o uv, que prepara o Python deste programa: 16 MB, github.com/astral-sh/uv
echo Downloading uv, which sets up Python for this program: 16 MB, github.com/astral-sh/uv
if not exist "ferramentas" mkdir "ferramentas"
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; $z='ferramentas\uv.zip'; try { Invoke-WebRequest -UseBasicParsing $env:UV_URL -OutFile $z; if ((Get-FileHash $z -Algorithm SHA256).Hash -ne $env:UV_SHA) { Write-Host 'SHA-256 diferente / mismatch'; exit 1 }; Expand-Archive $z 'ferramentas' -Force } finally { if (Test-Path $z) { Remove-Item $z } }"
if not errorlevel 1 if exist "ferramentas\uv.exe" set "UV=ferramentas\uv.exe"
exit /b 0

:falhou
echo Nao consegui preparar o programa. Confira a internet e tente de novo.
echo Setup failed. Check your connection and try again.
if "%~1"=="" pause
exit /b 1
