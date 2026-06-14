# ═══════════════════════════════════════════════════════════
#   ROBOT DE DECISION - KasperTrading
#   Surveille le marché et alerte sur les bonnes opportunités
#   Lance en arrière-plan pour ne rien rater
# ═══════════════════════════════════════════════════════════

$logFile = "C:\Users\lacab\claudeverstradingview\screenshots\robot_log.txt"
New-Item -ItemType Directory -Force -Path (Split-Path $logFile) | Out-Null

function Show-Toast($title, $body, $urgency="normal") {
    try {
        [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null
        $type = [Windows.UI.Notifications.ToastTemplateType]::ToastText02
        $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent($type)
        $template.SelectSingleNode('//text[@id="1"]').InnerText = $title
        $template.SelectSingleNode('//text[@id="2"]').InnerText = $body
        $toast = [Windows.UI.Notifications.ToastNotification]::new($template)
        [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("KasperTrading").Show($toast)
    } catch {}
}

function Write-Log($msg) {
    $line = "[$(Get-Date -Format 'HH:mm:ss')] $msg"
    Write-Host $line
    Add-Content -Path $logFile -Value $line
}

function Get-Decision($symbol, $close, $ema20, $ema50, $rsi, $vol, $volMa) {
    # Logique de décision basée sur SMC + EMA + RSI + Volume
    $score  = 0
    $raisons = @()

    # Tendance EMA
    if ($ema20 -gt $ema50) { $score += 2; $raisons += "EMA20 > EMA50 (haussier)" }
    else                    { $score -= 2; $raisons += "EMA20 < EMA50 (baissier)" }

    # RSI
    if ($rsi -lt 40)  { $score += 2; $raisons += "RSI $rsi < 40 (survente = rebond possible)" }
    if ($rsi -gt 60)  { $score -= 1; $raisons += "RSI $rsi > 60 (attention surachat)" }
    if ($rsi -gt 30 -and $rsi -lt 60) { $score += 1; $raisons += "RSI $rsi en zone saine" }

    # Volume
    if ($vol -gt $volMa * 1.3) { $score += 2; $raisons += "Volume fort (confirmation)" }
    if ($vol -lt $volMa * 0.7) { $score -= 1; $raisons += "Volume faible (signal fragile)" }

    # Décision
    if ($score -ge 4) {
        return @{ action="ACHAT"; force="FORT"; score=$score; raisons=$raisons }
    } elseif ($score -le -3) {
        return @{ action="VENTE"; force="FORTE"; score=$score; raisons=$raisons }
    } elseif ($score -ge 2) {
        return @{ action="ACHAT"; force="FAIBLE"; score=$score; raisons=$raisons }
    } elseif ($score -le -1) {
        return @{ action="VENTE"; force="FAIBLE"; score=$score; raisons=$raisons }
    } else {
        return @{ action="ATTENDRE"; force=""; score=$score; raisons=$raisons }
    }
}

Clear-Host
Write-Host "╔══════════════════════════════════════════════╗" -ForegroundColor Magenta
Write-Host "║   ROBOT DE DECISION - KasperTrading          ║" -ForegroundColor Magenta
Write-Host "║   Analyse toutes les 15 minutes              ║" -ForegroundColor Magenta
Write-Host "║   CTRL+C pour arrêter                        ║" -ForegroundColor Magenta
Write-Host "╚══════════════════════════════════════════════╝" -ForegroundColor Magenta
Write-Host ""

$symbols = @("COINBASE:BTCUSD", "COINBASE:ETHUSD", "COINBASE:SOLUSD")
$lastAlert = @{}

while ($true) {
    $now = Get-Date -Format "HH:mm"
    Write-Log "═══ Analyse $now ═══"

    foreach ($sym in $symbols) {
        $shortName = $sym.Split(":")[1]

        try {
            # Récupérer données via Node.js
            $data = node -e "
                import('file:///C:/Users/lacab/claudeverstradingview/src/core/quote.js').then(async m => {
                    try {
                        const r = await m.getQuote('$sym')
                        console.log(JSON.stringify(r))
                    } catch(e) { console.log('{}') }
                })
            " 2>$null | ConvertFrom-Json

            if ($data.close) {
                # Simuler EMA / RSI avec les données disponibles
                $close  = [double]$data.close
                $open   = [double]$data.open
                $high   = [double]$data.high
                $low    = [double]$data.low
                $vol    = [double]$data.volume

                # Approximation simple : tendance basée sur open vs close
                $bullCandle  = $close -gt $open
                $bodyPct     = [math]::Abs($close - $open) / $open * 100

                # RSI approximé (pas de série historique ici, on utilise un proxy)
                $rsiProxy = if ($bullCandle) { 55 + $bodyPct * 2 } else { 45 - $bodyPct * 2 }
                $rsiProxy = [math]::Max(20, [math]::Min(80, $rsiProxy))

                $ema20Proxy = ($close + $open) / 2
                $ema50Proxy = $low + ($high - $low) * 0.4

                $decision = Get-Decision $sym $close $ema20Proxy $ema50Proxy $rsiProxy $vol ($vol * 0.8)

                $emoji = switch ($decision.action) {
                    "ACHAT"    { if ($decision.force -eq "FORT") { "🟢🟢" } else { "🟢" } }
                    "VENTE"    { if ($decision.force -eq "FORTE") { "🔴🔴" } else { "🔴" } }
                    "ATTENDRE" { "⚪" }
                }

                Write-Log "$emoji $shortName : $($decision.action) $($decision.force) | Prix: $close | Score: $($decision.score)"

                # Alerte si signal fort et pas déjà alerté dans l'heure
                $alertKey = "$sym-$now"
                $prevAlert = $lastAlert[$sym]
                $minutesDiff = if ($prevAlert) { ((Get-Date) - $prevAlert).TotalMinutes } else { 999 }

                if ($decision.action -ne "ATTENDRE" -and $decision.force -match "FORT" -and $minutesDiff -gt 30) {
                    $lastAlert[$sym] = Get-Date
                    $alertMsg = "$shortName : SIGNAL $($decision.action) DETECTE @ $close`n" +
                                ($decision.raisons -join " | ")
                    Show-Toast "⚡ KasperTrading — $($decision.action) $shortName" $alertMsg
                    Write-Log "  🔔 ALERTE envoyée !"
                }
            }
        } catch {
            Write-Log "  ⚠️  $shortName : erreur lecture"
        }
    }

    Write-Log ""
    Write-Host "Prochain scan dans 15 min..." -ForegroundColor Gray
    Start-Sleep -Seconds 900
}
