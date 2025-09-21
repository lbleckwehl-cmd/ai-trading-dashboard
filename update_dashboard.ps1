
param(
    [string]$LocalPath = "C:\Bot\Kraken",
    [string]$CommitMessage = "update dashboard data",
    [int]$MaxLogLines = 1000
)

Write-Host "== Update Dashboard Daten ==" -ForegroundColor Cyan
if (-not (Test-Path $LocalPath)) { Write-Error "Pfad nicht gefunden: $LocalPath"; exit 1 }
Set-Location $LocalPath

$git = Get-Command git -ErrorAction SilentlyContinue
if (-not $git) { Write-Error "Git ist nicht installiert oder nicht im PATH."; exit 1 }

# Logfile ggf. kürzen (tail)
$logPath = Join-Path $LocalPath "logs\bot.log"
if (Test-Path $logPath) {
    $lines = Get-Content $logPath -Tail $MaxLogLines
    $lines | Set-Content $logPath -Encoding UTF8
    Write-Host "logs/bot.log auf letzte $MaxLogLines Zeilen gekürzt."
}

# Pull -> Add -> Commit -> Push
try { git pull --rebase } catch { Write-Warning "git pull fehlgeschlagen (evtl. erstes Push). Weiter..." }
git add data\* logs\bot.log 2>$null
$changes = git status --porcelain
if (-not $changes) {
    Write-Host "Keine Änderungen – nichts zu committen."
    exit 0
}
git commit -m $CommitMessage
try {
    git push
    Write-Host "Push OK." -ForegroundColor Green
} catch {
    Write-Error "Push fehlgeschlagen. Prüfe Zugang (GitHub Login/Token) und Remote-URL."
    exit 1
}
