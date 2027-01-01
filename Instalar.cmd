@echo off
setlocal
cd /d "%~dp0"
set "UV="
for /f "delims=" %%U in ('where uv.exe 2^>nul') do if not defined UV set "UV=%%U"
if not defined UV if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe" set "UV=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
if not defined UV (
    echo Falta o uv, que prepara o Python deste programa. Origem: astral-sh.uv, pelo winget da Microsoft.
    echo Para instalar, rode:  winget install --id astral-sh.uv -e --source winget
    echo Depois feche esta janela e abra o Instalar.cmd de novo.
    if "%~1"=="" pause
    exit /b 1
)
echo Preparando o programa nesta pasta...
"%UV%" sync --frozen --no-build --no-dev --inexact
if errorlevel 1 (
    echo Nao consegui preparar o programa. Confira a internet e tente de novo.
    if "%~1"=="" pause
    exit /b 1
)
".venv\Scripts\python.exe" instalar.py %*
set "FIM=%errorlevel%"
if "%~1"=="" pause
exit /b %FIM%
