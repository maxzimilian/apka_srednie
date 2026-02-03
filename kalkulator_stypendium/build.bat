@echo off
echo Building Scholarship Calculator EXE...
pip install pyinstaller customtkinter
pyinstaller --noconsole --onefile --collect-all customtkinter main.py
echo Done! The EXE is in the 'dist' folder.
pause
