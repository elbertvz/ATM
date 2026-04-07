@echo off
set ENV_NAME=.vatm

if exist %ENV_NAME%\Scripts\activate.bat (
    echo Activando entorno %ENV_NAME%...
    set UV_PROJECT_ENVIRONMENT=%ENV_NAME%
    prompt $G
    call %ENV_NAME%\Scripts\activate.bat
) else (
    echo Error: No se encontro la carpeta '%ENV_NAME%'.
    pause
)