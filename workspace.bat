@echo off

echo Activando Workspace para %ENV_NAME%...
call code .
call start "Main" cmd /k 
call start "Git" cmd /k git status
call start "Gemini" cmd /k gemini
call start "Codex" cmd /k codex
call start "Claude" cmd /k claude
call start "Jupyter" cmd /k jupyter lab
call start "App Local" cmd /k jupyter lab
call start "Server" cmd /k 
call start "Git Server" cmd /k 
call start "Claude Server" cmd /k 
call start "Jupyter Server" cmd /k 