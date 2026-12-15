@echo off
rem Abre la app completa con doble clic: motor (API), pantalla (React) y navegador.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo No se encontro el entorno de Python ^(.venv^).
  echo Sigue primero los pasos de instalacion del README.
  pause
  exit /b 1
)

if not exist "frontend\node_modules" (
  echo Instalando la pantalla por primera vez, espera un momento...
  call npm --prefix frontend install || (pause & exit /b 1)
)

start "Metrados - motor (API)" cmd /k ".venv\Scripts\python -m uvicorn api.main:app --port 8000"
start "Metrados - pantalla (React)" cmd /k "npm --prefix frontend run dev -- --port 5173 --strictPort"

echo Abriendo el navegador...
timeout /t 6 /nobreak >nul
start "" http://localhost:5173
