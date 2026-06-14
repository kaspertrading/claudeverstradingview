@echo off
mkdir "C:\Users\lacab\claudeverstradingview\screenshots" 2>nul
echo Auto-screenshot demarre - toutes les heures
echo Appuie sur CTRL+C pour arreter
echo.
:loop
claudeverstradingview screenshot
echo [%date% %time%] Screenshot pris
timeout /t 3600 >nul
goto loop
