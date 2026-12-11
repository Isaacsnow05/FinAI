@echo off
REM Abre FinAI en el navegador. Doble clic en este archivo.
cd /d "%~dp0"
python -m streamlit run app.py
pause
