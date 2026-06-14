# Surveillance BTC - Alerte BUY automatique
Write-Host "Surveillance BTC demarre..." -ForegroundColor Cyan
Write-Host "Verification toutes les 15 minutes. CTRL+C pour arreter." -ForegroundColor Yellow
Write-Host ""

function Send-Notification($title, $message, $color) {
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
    
    $template = @"
<toast>
    <visual>
        <binding template="ToastGeneric">
            <text>$title</text>
            <text>$message</text>
        </binding>
    </visual>
</toast>
"@
    $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
    $xml.LoadXml($template)
    $toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
    $notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("TradingAlert")
    $notifier.Show($toast)
}

$dernierSignal = ""

while ($true) {
    try {
        # Recuperer les valeurs des indicateurs
        $state = claudeverstradingview values 2>&1 | ConvertFrom-Json -ErrorAction SilentlyContinue
        $quote = claudeverstradingview quote 2>&1 | ConvertFrom-Json -ErrorAction SilentlyContinue
        
        $heure = Get-Date -Format "HH:mm"
        $prix = if ($quote.last) { $quote.last } else { "?" }
        
        Write-Host "[$heure] BTC: $prix$ - Verification en cours..." -ForegroundColor Gray
        
        # Prendre un screenshot pour analyse visuelle
        claudeverstradingview screenshot 2>&1 | Out-Null
        
        # Verifier le brief pour le biais
        $brief = claudeverstradingview brief 2>&1
        
        if ($brief -match "Haussier" -and $dernierSignal -ne "BUY") {
            $dernierSignal = "BUY"
            Write-Host "*** SIGNAL BUY DETECTE! BTC @ $prix$ ***" -ForegroundColor Green -BackgroundColor DarkGreen
            Send-Notification "🟢 SIGNAL BUY - BTC" "Bitcoin @ $prix$ - Tendance Haussiere detectee!"
            
            # Son d alerte
            [console]::beep(1000, 500)
            [console]::beep(1200, 500)
        }
        elseif ($brief -match "Baissier" -and $dernierSignal -ne "SELL") {
            $dernierSignal = "SELL"
            Write-Host "[$heure] Tendance Baissiere - Attendre signal BUY" -ForegroundColor Red
        }
        else {
            Write-Host "[$heure] Pas de signal BUY - Attente..." -ForegroundColor Yellow
        }
    }
    catch {
        Write-Host "Erreur: $_" -ForegroundColor Red
    }
    
    # Attendre 15 minutes
    Start-Sleep -Seconds 900
}
