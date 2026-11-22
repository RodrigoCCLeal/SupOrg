@echo off
rem Abre o Organizador com dois cliques.
rem Na primeira vez, cria o ambiente virtual em app\.venv e instala as dependencias.
title Organizador
cd /d "%~dp0app"

if exist ".venv\Scripts\python.exe" goto iniciar

echo Preparando o Organizador pela primeira vez. Isso leva um minuto...
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 -m venv .venv
) else (
    python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Nao encontrei o Python. Instale em https://www.python.org/downloads/
    echo e marque a opcao "Add python.exe to PATH".
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
    echo.
    echo Falha ao instalar as dependencias. Verifique sua conexao e tente de novo.
    rmdir /s /q .venv
    pause
    exit /b 1
)

:iniciar
".venv\Scripts\python.exe" iniciar.py %*
if errorlevel 1 pause
