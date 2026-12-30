@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "B="
for /f "delims=" %%i in ('where blender 2^>nul') do if not defined B set "B=%%i"
if not defined B for /f "delims=" %%i in ('dir /b /ad /o-n "%ProgramFiles%\Blender Foundation" 2^>nul') do if not defined B set "B=%ProgramFiles%\Blender Foundation\%%i\blender.exe"
if not defined B (
  echo No encuentro Blender. Es gratis: descargalo de https://www.blender.org/download/ e instalalo, y vuelve a abrir este archivo.
  pause
  exit /b 1
)
echo Renderizando todas las estancias en 4K. Las imagenes quedan en la carpeta "renders".
"%B%" -b -P renderizar_en_blender.py
if exist renders start "" renders
pause
