<#
.SYNOPSIS
    Launch TradingView Desktop (Microsoft Store / MSIX build) with Chrome DevTools
    Protocol (CDP) remote debugging enabled.

.DESCRIPTION
    The bundled launch_tv_debug.bat only handles standalone (non-Store) installs.
    The Store/MSIX build lives in the protected WindowsApps folder and cannot be
    launched directly with a --remote-debugging-port flag:
      - direct exe launch          -> Access Denied (WindowsApps ACL)
      - Invoke-CommandInDesktopPackage -> app starts then instantly exits
      - shell:AppsFolder activation -> runs but cannot pass Chromium switches

    The COM IApplicationActivationManager::ActivateApplication DOES place its
    argument string on the app's real command line, where Chromium reads the
    --remote-debugging-port switch. That is the mechanism used here.

    NOTE: connect to CDP on http://127.0.0.1:PORT, NOT http://localhost:PORT --
    localhost resolves to IPv6 (::1) first but Chromium's CDP binds IPv4 only.

.PARAMETER Port
    CDP port to bind. Defaults to 9222.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\launch_tv_debug.ps1
    powershell -ExecutionPolicy Bypass -File scripts\launch_tv_debug.ps1 9223
#>

param(
    [int]$Port = 9222
)

$ErrorActionPreference = 'Stop'

# --- Locate the TradingView MSIX package ---
$pkg = Get-AppxPackage *TradingView* | Select-Object -First 1
if (-not $pkg) {
    Write-Error "TradingView Store/MSIX package not found (Get-AppxPackage *TradingView*). Is it installed from the Microsoft Store?"
    exit 1
}

$app = (Get-AppxPackageManifest $pkg).Package.Applications.Application | Select-Object -First 1
$aumid = "$($pkg.PackageFamilyName)!$($app.Id)"
Write-Host "Package : $($pkg.PackageFullName)"
Write-Host "AUMID   : $aumid"

# --- Kill any running instances (so the new one binds the debug port) ---
$running = Get-Process TradingView -ErrorAction SilentlyContinue
if ($running) {
    Write-Host "Stopping $($running.Count) existing TradingView process(es)..."
    $running | Stop-Process -Force
    Start-Sleep -Seconds 3
}

# --- Activate via COM with the debug switch on the command line ---
$src = @"
using System;
using System.Runtime.InteropServices;
[ComImport, Guid("2e941141-7f97-4756-ba1d-9decde894a3d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IApplicationActivationManager {
    int ActivateApplication([In] string appUserModelId, [In] string arguments, [In] int options, [Out] out uint processId);
    int ActivateForFile(string appUserModelId, IntPtr itemArray, string verb, out uint processId);
    int ActivateForProtocol(string appUserModelId, IntPtr itemArray, out uint processId);
}
[ComImport, Guid("45BA127D-10A8-46EA-8AB7-56EA9078943C")]
public class ApplicationActivationManager { }
public static class TvActivator {
    public static uint Run(string aumid, string args) {
        var mgr = (IApplicationActivationManager)(new ApplicationActivationManager());
        uint pid;
        int hr = mgr.ActivateApplication(aumid, args, 0, out pid);
        if (hr != 0) Marshal.ThrowExceptionForHR(hr);
        return pid;
    }
}
"@
if (-not ('TvActivator' -as [type])) {
    Add-Type -TypeDefinition $src -Language CSharp
}

Write-Host "Activating with --remote-debugging-port=$Port ..."
$rootPid = [TvActivator]::Run($aumid, "--remote-debugging-port=$Port")
Write-Host "Launched (root pid $rootPid). Waiting for CDP..."

# --- Poll the CDP endpoint (IPv4!) ---
$ok = $false
foreach ($i in 1..20) {
    Start-Sleep -Seconds 1
    try {
        $ver = Invoke-RestMethod "http://127.0.0.1:$Port/json/version" -TimeoutSec 2
        Write-Host ""
        Write-Host "CDP ready at http://127.0.0.1:$Port"
        Write-Host "  Browser : $($ver.Browser)"
        Write-Host "  WS      : $($ver.webSocketDebuggerUrl)"
        $ok = $true
        break
    } catch {
        Write-Host "  still waiting... (t+${i}s)"
    }
}

if (-not $ok) {
    Write-Error "CDP did not come up on 127.0.0.1:$Port within timeout."
    exit 1
}
