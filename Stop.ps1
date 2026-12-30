# Arrêt coopératif du serveur MultiMarket, y compris après fermeture du navigateur.
[CmdletBinding()]
param(
    [ValidateRange(1, 65535)][int]$Port,
    [switch]$Etat,
    [switch]$FermerPowerBI
)

$ErrorActionPreference = 'Stop'

function Get-MultiMarketListeners {
    $tcp = [System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties()
    $tcp.GetActiveTcpListeners() | Where-Object { $_.Address.Equals([System.Net.IPAddress]::Loopback) } |
        Select-Object -ExpandProperty Port
}

function Invoke-MultiMarketApi([int]$Numero, [string]$Action) {
    $url = "http://127.0.0.1:$Numero"
    Invoke-RestMethod -UseBasicParsing -Uri "$url/api/$Action" -Method Post -TimeoutSec 6 -MaximumRedirection 0 `
        -Headers @{Origin=$url; 'X-MultiMarket'='1'} -ContentType 'application/json' -Body '{}'
}

$candidats = if ($Port) { $Port } else { 8765..8769 }
$serveurs = @()
foreach ($numero in Get-MultiMarketListeners) {
    if ($numero -notin $candidats) { continue }
    try {
        $page = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$numero/" -TimeoutSec 3 -MaximumRedirection 0
        if ($page.Content -notmatch '<title>MultiMarket · MongoDB</title>') { continue }
        $info = Invoke-MultiMarketApi $numero 'etat'
        if ($info.actifs -isnot [array] -or $info.collecte -isnot [bool]) { continue }
    } catch {
        Write-Warning "Impossible de vérifier le port $numero. Aucun arrêt demandé sur ce port."
        continue
    }
    $serveurs += $numero
    $sources = if ($info.actifs.Count) { $info.actifs -join ', ' } else { 'aucun' }
    Write-Host "MultiMarket sur le port $numero. Générateurs actifs : $sources."
}
if ($serveurs.Count -eq 0) {
    Write-Host 'Aucun serveur MultiMarket reconnu sur les ports vérifiés.'
}
if ($Etat) { return }
if ($serveurs.Count -gt 1) {
    throw 'Plusieurs interfaces sont ouvertes. Précisez celle à arrêter avec .\Stop.ps1 -Port 8765 par exemple.'
}
if ($serveurs.Count -eq 1) {
    $numero = $serveurs[0]
    # Le serveur arrête ses sources, termine son dernier passage puis ferme le client MongoDB.
    $ecoute = Get-NetTCPConnection -State Listen -LocalAddress '127.0.0.1' -LocalPort $numero -ErrorAction SilentlyContinue
    $processus = if ($ecoute) { Get-Process -Id $ecoute.OwningProcess -ErrorAction SilentlyContinue }
    $reponse = Invoke-MultiMarketApi $numero 'quitter'
    if ($reponse.fermeture -ne $true) { throw 'Fermeture non confirmée par le serveur.' }
    $limite = [DateTime]::UtcNow.AddSeconds(20)
    do {
        Start-Sleep -Milliseconds 250
        $ouvert = $numero -in (Get-MultiMarketListeners)
        $enCours = $processus -and -not $processus.HasExited
    } while (($ouvert -or $enCours) -and [DateTime]::UtcNow -lt $limite)
    if ($ouvert -or $enCours) {
        throw 'Arrêt demandé mais non confirmé après 20 secondes. Aucun processus forcé. Vérifiez .\Stop.ps1 -Etat.'
    }
    Write-Host "MultiMarket arrêté. Port $numero libéré. Le service MongoDB reste disponible." -ForegroundColor Green
    $depot = Join-Path $PSScriptRoot 'data\sources'
    if ((Test-Path -LiteralPath $depot) -and (Get-ChildItem -LiteralPath $depot -Filter '*.json' -Recurse -File | Select-Object -First 1)) {
        Write-Warning 'Des fichiers restent à collecter. Vérifiez MongoDB puis lancez python projet.py actualiser.'
    }
}
if ($FermerPowerBI) {
    $rapports = @(Get-Process -Name PBIDesktop -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowTitle -match '^MultiMarket(\.pbix)?(\s+- Power BI Desktop)?$' })
    if ($rapports.Count -eq 1) {
        if ($rapports[0].CloseMainWindow()) {
            Write-Host 'Fermeture demandée à Power BI. Enregistrez vos modifications si nécessaire.'
        } else {
            Write-Warning 'Fermez la fenêtre MultiMarket dans Power BI manuellement.'
        }
    } else {
        Write-Host 'Aucune fenêtre Power BI unique identifiée pour MultiMarket. Aucune fermeture demandée.'
    }
}
