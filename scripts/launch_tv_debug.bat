@echo off
echo Lancement de Chrome + TradingView en mode debug...
taskkill /F /IM chrome.exe >nul 2>&1
timeout /t 2 >nul
start "" "C:\Users\lacab\AppData\Local\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\Users\lacab\chrome-cdp-profile" "https://www.tradingview.com"
echo.
echo Chrome lance sur TradingView (port 9222).
echo Vous pouvez maintenant utiliser tv_health_check dans Claude.
pause
