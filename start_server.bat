@echo off
title LUFFY server
cd /d C:\Projects\luffy
call venv\Scripts\activate.bat
python -m uvicorn server:app --host 127.0.0.1 --port 8765
pause