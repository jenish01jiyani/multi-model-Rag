@echo off
cd /d D:\broccode\ChatPDF-main
set DJANGO_SETTINGS_MODULE=gujarati_rag.settings
.venv\Scripts\python.exe -m django runserver 0.0.0.0:8000
