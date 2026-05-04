@echo off
echo Starting NPTEL Certificate Verification System...
cd /d "e:\nptel"
call .\venv\Scripts\activate.bat
python app.py
pause
