@echo off
title Proxy SSH - Launcher

echo [1/3] Verificando tunel SSH en puerto 1080...
netstat -an | findstr "127.0.0.1:1080" | findstr "LISTENING" >nul
if errorlevel 1 (
    echo ERROR: El tunel SSH no esta activo.
    echo Abri una ventana aparte y corre:
    echo   ssh -D 1080 da-dev@10.22.10.174
    pause
    exit /b 1
)
echo     OK - Puerto 1080 activo.

echo [2/3] Levantando puente HTTP a SOCKS5 en puerto 8080...
tasklist /fi "windowtitle eq hpts-bridge" 2>nul | findstr "cmd.exe" >nul
if errorlevel 1 (
    start "hpts-bridge" /min cmd /c "hpts -s 127.0.0.1:1080 -p 8080"
    timeout /t 2 /nobreak >nul
)
echo     OK - Puente listo.

echo [3/3] Configurando proxy...
set HTTP_PROXY=http://127.0.0.1:8080
set HTTPS_PROXY=http://127.0.0.1:8080

echo.
echo Que queres lanzar?
echo   [1] Claude Code
echo   [2] VSCode (carpeta actual)
echo   [3] Ambos
echo.
set /p opcion="Opcion (1/2/3): "

if "%opcion%"=="1" goto claude
if "%opcion%"=="2" goto vscode
if "%opcion%"=="3" goto ambos
echo Opcion invalida.
pause
exit /b 1

:claude
claude
goto fin

:vscode
code .
goto fin

:ambos
start "claude" cmd /k "set HTTP_PROXY=http://127.0.0.1:8080 && set HTTPS_PROXY=http://127.0.0.1:8080 && claude"
code .
goto fin

:fin