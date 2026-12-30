# Démarrage identique au double-clic sur Lancer_MultiMarket.bat.
[CmdletBinding()]
param([switch]$Verifier)

$ErrorActionPreference = 'Stop'
$lanceur = Join-Path $PSScriptRoot 'Lancer_MultiMarket.bat'
if ($Verifier) {
    & $lanceur --verifier
} else {
    & $lanceur
}
if ($LASTEXITCODE -ne 0) {
    throw 'MultiMarket a signalé un problème. Consultez le RunBook.'
}
if (-not $Verifier) {
    Write-Host 'Pour arrêter MultiMarket, exécutez .\Stop.ps1 ou double-cliquez sur Arreter_MultiMarket.bat.'
}
