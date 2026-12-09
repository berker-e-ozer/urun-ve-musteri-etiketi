@echo off
cd /d "%~dp0"
:dongu
python kopru.py
echo Kopru durdu, 5 saniye sonra yeniden baslatiliyor...
timeout /t 5 /nobreak >nul
goto dongu
