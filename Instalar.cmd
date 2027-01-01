@echo off
setlocal
cd /d "%~dp0"
set "UV="
for /f "delims=" %%U in ('where uv.exe 2^>nul') do if not defined UV set "UV=%%U"
if not defined UV if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe" set "UV=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
if not defined UV (
    echo Falta o uv, que prepara o Python deste programa. Origem: astral-sh.uv, pelo winget da Microsoft.
    echo uv is missing. It sets up Python for this program. Source: astral-sh.uv, from Microsoft winget.
    echo Para instalar / To install:  winget install --id astral-sh.uv -e --source winget
    echo Depois feche esta janela e abra o Instalar.cmd de novo.
    echo Then close this window and open Instalar.cmd again.
    if "%~1"=="" pause
    exit /b 1
)
echo Preparando o programa nesta pasta...
echo Setting up the program in this folder...
"%UV%" sync --frozen --no-build --no-dev --inexact
if errorlevel 1 (
    echo Nao consegui preparar o programa. Confira a internet e tente de novo.
    echo Setup failed. Check your connection and try again.
    if "%~1"=="" pause
    exit /b 1
)
".venv\Scripts\python.exe" instalar.py %*
set "FIM=%errorlevel%"
if "%~1"=="" pause
exit /b %FIM%
