
param(
    [string]$RepoUrl = "https://github.com/lbleckwehl-cmd/ai-trading-dashboard.git",
    [string]$LocalPath = "C:\Bot\Kraken"
)

Write-Host "== Initialisiere Git-Repo ==" -ForegroundColor Cyan
if (-not (Test-Path $LocalPath)) { 
    Write-Error "Pfad nicht gefunden: $LocalPath"; exit 1 
}
Set-Location $LocalPath

# Git prüfen
$git = Get-Command git -ErrorAction SilentlyContinue
if (-not $git) { Write-Error "Git ist nicht installiert oder nicht im PATH."; exit 1 }

# Repo initialisieren falls nötig
if (-not (Test-Path (Join-Path $LocalPath ".git"))) { 
    git init | Out-Null 
    Write-Host "Git initialisiert." -ForegroundColor Green
}

# Remote setzen/aktualisieren
$remote = (git remote) -join ""
if ($remote -ne "origin") { 
    if ($remote) { git remote remove $remote | Out-Null }
    git remote add origin $RepoUrl
    Write-Host "Remote 'origin' gesetzt: $RepoUrl" -ForegroundColor Green
} else {
    git remote set-url origin $RepoUrl
    Write-Host "Remote 'origin' aktualisiert: $RepoUrl" -ForegroundColor Green
}

# .gitignore für große/volatile Dateien
$gitignore = @"
# Logs groß halten wir klein
logs/*.old
logs/*.gz
*.tmp
*.bak
# Optional: OHLCV-Archive auslassen
data/ohlcv_archive/
"@
$giPath = Join-Path $LocalPath ".gitignore"
$gitignore | Out-File -FilePath $giPath -Encoding UTF8

# Erst-Commit falls nötig
$headOk = $false
try { git rev-parse --verify HEAD | Out-Null; $headOk = $true } catch { $headOk = $false }
if (-not $headOk) {
    git add .
    git commit -m "initial commit"
    Write-Host "Initial commit erstellt." -ForegroundColor Green
    git branch -M main
    try { git push -u origin main } catch { Write-Warning "Push fehlgeschlagen. Bitte bei GitHub Repo anlegen & Rechte prüfen." }
} else {
    Write-Host "Repo existiert bereits. Kein Initial-Commit nötig."
}

Write-Host "Fertig." -ForegroundColor Cyan
