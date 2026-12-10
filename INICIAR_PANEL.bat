@echo off
rem ElectroVision AI - abre el panel de control en el navegador
rem   Doble clic: panel normal (Arduino y ESP32-CAM por USB)
rem   INICIAR_PANEL.bat --demo : sin hardware, con datos simulados para ensayar
cd /d "%~dp0python"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -c "import serial, PIL, numpy" 2>nul || (
  echo Instalando dependencias de requirements.txt ^(solo la primera vez^)...
  %PY% -m pip install -r requirements.txt
)
%PY% app_electrovision.py %*
pause
