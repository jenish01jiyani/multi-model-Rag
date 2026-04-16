@echo off
cd /d D:\broccode\ChatPDF-main
set DJANGO_SETTINGS_MODULE=gujarati_rag.settings
echo Starting Django server...
.venv\Scripts\python.exe -m django runserver 0.0.0.0:8000
pause
