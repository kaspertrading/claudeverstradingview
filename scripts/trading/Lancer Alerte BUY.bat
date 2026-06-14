@echo off
echo ========================================
echo   SURVEILLANCE BTC - ALERTE BUY
echo ========================================
echo.
echo Chrome doit etre ouvert sur TradingView.
echo Verification toutes les 15 minutes.
echo CTRL+C pour arreter.
echo.
powershell -ExecutionPolicy Bypass -File "C:\Users\lacab\claudeverstradingview\scripts\trading\alerte_buy.ps1"
pause
