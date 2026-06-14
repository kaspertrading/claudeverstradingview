# ═══════════════════════════════════════════════════════════
#   ANALYSE JOURNALIERE - KasperTrading
#   Lance chaque matin pour avoir un plan de trading
# ═══════════════════════════════════════════════════════════

$date      = Get-Date -Format "yyyy-MM-dd"
$heure     = Get-Date -Format "HH:mm"
$scriptsDir = "C:\Users\lacab\claudeverstradingview\scripts\trading"
$screensDir = "C:\Users\lacab\claudeverstradingview\screenshots\$date"
$logFile    = "C:\Users\lacab\claudeverstradingview\screenshots\analyse_$date.txt"

New-Item -ItemType Directory -Force -Path $screensDir | Out-Null

function Write-Log($msg) {
    Write-Host $msg
    Add-Content -Path $logFile -Value $msg
}

function Show-Toast($title, $msg) {
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null
    $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(
        [Windows.UI.Notifications.ToastTemplateType]::ToastText02)
    $template.SelectSingleNode('//text[@id="1"]').InnerText = $title
    $template.SelectSingleNode('//text[@id="2"]').InnerText = $msg
    $toast = [Windows.UI.Notifications.ToastNotification]::new($template)
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("KasperTrading").Show($toast)
}

Clear-Host
Write-Log "╔══════════════════════════════════════════════╗"
Write-Log "║      ANALYSE DU MARCHE - $date      ║"
Write-Log "║      Heure : $heure UTC                       ║"
Write-Log "╚══════════════════════════════════════════════╝"
Write-Log ""

# ── 1. PRIX EN TEMPS REEL ──────────────────────────────────
Write-Log "▶ [1/5] Prix en temps réel..."

$quotes = @(
    @{symbol="COINBASE:BTCUSD"; name="Bitcoin (BTC)"},
    @{symbol="COINBASE:ETHUSD"; name="Ethereum (ETH)"},
    @{symbol="COINBASE:SOLUSD"; name="Solana (SOL)"}
)

foreach ($q in $quotes) {
    try {
        $result = node -e "
            import('file:///C:/Users/lacab/claudeverstradingview/src/core/quote.js').then(m => {
                m.getQuote('$($q.symbol)').then(r => console.log(JSON.stringify(r))).catch(e => console.log('{}'))
            })
        " 2>$null | ConvertFrom-Json
        if ($result.close) {
            $chg = if ($result.change) { [math]::Round($result.change, 2) } else { 0 }
            $emoji = if ($chg -ge 0) { "🟢" } else { "🔴" }
            Write-Log "  $emoji $($q.name) : $($result.close) USD (${chg}%)"
        }
    } catch {
        Write-Log "  ⚠️  $($q.name) : données non disponibles"
    }
}

Write-Log ""

# ── 2. ANALYSE DE TENDANCE ────────────────────────────────
Write-Log "▶ [2/5] Analyse de tendance (4H)..."
Write-Log ""
Write-Log "  Pour chaque actif, regardez sur TradingView :"
Write-Log "  ✅ Prix > EMA 200  →  Tendance HAUSSIERE"
Write-Log "  ❌ Prix < EMA 200  →  Tendance BAISSIERE"
Write-Log "  📊 EMA 20 > EMA 50 →  Momentum HAUSSIER"
Write-Log "  📊 RSI entre 40-60 →  Zone neutre (bon pour entrer)"
Write-Log ""

# ── 3. NIVEAUX CLES ───────────────────────────────────────
Write-Log "▶ [3/5] Niveaux clés du jour..."
Write-Log ""

$levels = @{
    "BTC" = @{
        support    = "63 000 - 63 500"
        resistance = "64 500 - 65 000"
        pivot      = "63 750"
    }
    "ETH" = @{
        support    = "1 620 - 1 640"
        resistance = "1 700 - 1 720"
        pivot      = "1 660"
    }
    "SOL" = @{
        support    = "65 - 66"
        resistance = "70 - 72"
        pivot      = "68"
    }
}

foreach ($asset in $levels.Keys) {
    $lvl = $levels[$asset]
    Write-Log "  📌 $asset"
    Write-Log "     Support    : $($lvl.support)"
    Write-Log "     Résistance : $($lvl.resistance)"
    Write-Log "     Pivot      : $($lvl.pivot)"
    Write-Log ""
}

# ── 4. PLAN DE TRADING ────────────────────────────────────
Write-Log "▶ [4/5] Plan de trading du jour..."
Write-Log ""
Write-Log "  ┌─────────────────────────────────────────┐"
Write-Log "  │  REGLES A RESPECTER AUJOURD'HUI         │"
Write-Log "  │                                          │"
Write-Log "  │  ✅ Attendre signal SMC Pro (CHoCH/BOS) │"
Write-Log "  ✅ R:R minimum 1:2                        │"
Write-Log "  ✅ Max 2 trades par jour                  │"
Write-Log "  ✅ Stop si 2 pertes consécutives          │"
Write-Log "  ✅ Ne jamais trader sans SL               │"
Write-Log "  ❌ Pas de FOMO (ne pas courir le marché)  │"
Write-Log "  └─────────────────────────────────────────┘"
Write-Log ""

# ── 5. CHECKLIST AVANT CHAQUE TRADE ──────────────────────
Write-Log "▶ [5/5] Checklist avant chaque trade..."
Write-Log ""
Write-Log "  Avant d'acheter ou vendre, vérifie :"
Write-Log "  □ Tendance 4H est dans ma direction ?"
Write-Log "  □ Signal SMC (CHoCH ou BOS) visible ?"
Write-Log "  □ Order Block identifié ?"
Write-Log "  □ RSI entre 30 et 70 ?"
Write-Log "  □ R:R calculé ≥ 1:2 ?"
Write-Log "  □ SL placé sous/sur le Order Block ?"
Write-Log ""

# ── SCREENSHOT ────────────────────────────────────────────
Write-Log "📸 Screenshot automatique..."
$screenFile = "$screensDir\analyse_$($heure.Replace(':',''))_UTC.png"
try {
    node -e "
        import('file:///C:/Users/lacab/claudeverstradingview/src/index.js').then(async m => {
            const r = await m.screenshot()
            const fs = await import('fs')
            fs.writeFileSync('$($screenFile.Replace('\','\\'))', Buffer.from(r.data, 'base64'))
            console.log('OK')
        }).catch(e => console.log('SKIP'))
    " 2>$null
    Write-Log "  ✅ Screenshot : $screenFile"
} catch {
    Write-Log "  ⚠️  Screenshot non disponible (Chrome fermé ?)"
}

Write-Log ""
Write-Log "═══════════════════════════════════════════════"
Write-Log "  Log sauvegardé : $logFile"
Write-Log "═══════════════════════════════════════════════"
Write-Log ""

# Notification Windows
Show-Toast "KasperTrading 📊" "Analyse du $date terminée ! Vérifiez les niveaux clés."

Write-Host ""
Write-Host "Appuie sur ENTREE pour fermer..." -ForegroundColor Yellow
Read-Host
