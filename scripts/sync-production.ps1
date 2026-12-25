param(
    [string]$LiveRoot = "$env:LOCALAPPDATA\SmartBilingualReader",
    [string]$BackupRoot = "$env:LOCALAPPDATA\Eriora-Private\sync-backups",
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
# Only modules written for both hosts. Package files such as queue.py would shadow
# the Python standard library in the reader's folder.
$source = @('eriora_text.py', 'smart_text.py', 'ocr_text.py', 'line_ocr.py', 'brief.py', 'picture.py', 'block_text.py', 'loanwords.json', 'english_words.py', 'english_words.json')

if (-not (Test-Path -LiteralPath $LiveRoot)) { throw "Üretim dizini bulunamadı: $LiveRoot" }
$changed = foreach ($name in $source) {
    $from = Join-Path $repoRoot "trxyz_tts\$name"
    if (-not (Test-Path -LiteralPath $from)) { throw "Kaynak bulunamadı: $from" }
    $live = Join-Path $LiveRoot $name
    if (-not (Test-Path -LiteralPath $live) -or (Get-FileHash -LiteralPath $from).Hash -ne (Get-FileHash -LiteralPath $live).Hash) { $name }
}

if (-not $changed) { Write-Output 'Ortak dosyalar güncel.'; exit 0 }
if (-not $Apply) {
    Write-Output 'Önizleme. Değişiklik yapılmadı. Güncellenecek dosyalar:'
    $changed
    exit 0
}

$backup = Join-Path $BackupRoot (Get-Date -Format 'yyyyMMdd-HHmmss')
New-Item -ItemType Directory -Force $backup | Out-Null
foreach ($name in $changed) {
    $live = Join-Path $LiveRoot $name
    if (Test-Path -LiteralPath $live) { Copy-Item -LiteralPath $live -Destination $backup }
    Copy-Item -LiteralPath (Join-Path $repoRoot "trxyz_tts\$name") -Destination $live -Force
}
Write-Output "Ortak dosyalar kopyalandı. Yedek: $backup. Etkinleşmesi için okuyucuyu yeniden başlatın."
