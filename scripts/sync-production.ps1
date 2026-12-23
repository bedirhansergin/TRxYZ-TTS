param(
    [string]$LiveRoot = "$env:LOCALAPPDATA\SmartBilingualReader",
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$source = @('eriora_text.py', 'turkish.py', 'language.py', 'queue.py', 'audio_sink.py', 'engine.py', 'litert.py', 'gui.py', 'dictionary.json')
$target = Join-Path $env:LOCALAPPDATA 'Eriora-Private\candidate'

if (-not (Test-Path $LiveRoot)) { throw "Üretim dizini bulunamadı: $LiveRoot" }
foreach ($name in $source) {
    $from = Join-Path $repoRoot "trxyz_tts\$name"
    if (-not (Test-Path $from)) { throw "Kaynak bulunamadı: $from" }
}

if (-not $Apply) {
    Write-Output "Önizleme. Değişiklik yapılmadı."
    foreach ($name in $source) { Write-Output $name }
    exit 0
}

New-Item -ItemType Directory -Force $target | Out-Null
foreach ($name in $source) {
    $from = Join-Path $repoRoot "trxyz_tts\$name"
    $to = Join-Path $target $name
    Copy-Item -LiteralPath $from -Destination $to -Force
    $live = Join-Path $LiveRoot $name
    $backup = Join-Path $target "$name.before-sync"
    if (Test-Path $live) { Copy-Item -LiteralPath $live -Destination $backup -Force }
    Copy-Item -LiteralPath $from -Destination $live -Force
}
Write-Output "Eriora ortak kaynakları üretim dizinine kopyalandı."
