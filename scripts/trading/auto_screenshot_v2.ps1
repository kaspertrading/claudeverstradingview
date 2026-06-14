# ═══════════════════════════════════════════════════════════
#   AUTO-SCREENSHOT - KasperTrading
#   Prend un screenshot toutes les X minutes automatiquement
# ═══════════════════════════════════════════════════════════

param(
    [int]$IntervalMinutes = 30   # Screenshot toutes les 30 min par défaut
)

$screensDir = "C:\Users\lacab\claudeverstradingview\screenshots"
New-Item -ItemType Directory -Force -Path $screensDir | Out-Null

function Take-Screenshot {
    $date   = Get-Date -Format "yyyy-MM-dd"
    $heure  = Get-Date -Format "HH-mm"
    $folder = "$screensDir\$date"
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    $file = "$folder\chart_$heure.png"

    $result = node -e "
        import('file:///C:/Users/lacab/claudeverstradingview/src/index.js').then(async m => {
            try {
                const r = await m.screenshot()
                const fs = await import('fs')
                fs.writeFileSync('$($file.Replace('\','\\'))', Buffer.from(r.data, 'base64'))
                console.log('OK:$($file.Replace('\','\\'))')
            } catch(e) { console.log('ERR:' + e.message) }
        })
    " 2>$null

    return @{ file=$file; ok=($result -like "OK:*") }
}

Clear-Host
Write-Host "╔══════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   AUTO-SCREENSHOT KasperTrading      ║" -ForegroundColor Cyan
Write-Host "║   Intervalle : $IntervalMinutes minutes           ║" -ForegroundColor Cyan
Write-Host "║   CTRL+C pour arrêter                ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

$count = 0
while ($true) {
    $count++
    $now = Get-Date -Format "HH:mm:ss"
    Write-Host "[$now] 📸 Screenshot #$count..." -NoNewline

    $r = Take-Screenshot
    if ($r.ok) {
        Write-Host " ✅ Sauvegardé" -ForegroundColor Green
    } else {
        Write-Host " ⚠️  Échec (TradingView ouvert ?)" -ForegroundColor Yellow
    }

    $nextTime = (Get-Date).AddMinutes($IntervalMinutes).ToString("HH:mm")
    Write-Host "   Prochain screenshot à $nextTime" -ForegroundColor Gray

    Start-Sleep -Seconds ($IntervalMinutes * 60)
}
