@echo off
echo ============================================
echo    ANALYSE DU MARCHE - %date%
echo ============================================
echo.

echo [1/5] Verification connexion...
claudeverstradingview status
echo.

echo [2/5] Prix en temps reel...
claudeverstradingview quote
echo.

echo [3/5] Etat du graphique...
claudeverstradingview state
echo.

echo [4/5] Brief watchlist...
claudeverstradingview brief
echo.

echo [5/5] Screenshot du chart...
mkdir "C:\Users\lacab\claudeverstradingview\screenshots" 2>nul
for /f "tokens=1-3 delims=/:. " %%a in ("%time%") do set HEURE=%%a%%b%%c
claudeverstradingview screenshot --output "C:\Users\lacab\claudeverstradingview\screenshots\analyse_%date:~-4%%date:~3,2%%date:~0,2%_%HEURE%.png"
echo.

echo ============================================
echo    ANALYSE TERMINEE
echo ============================================
pause
