$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (!(Test-Path '.venv\Scripts\python.exe')) { throw 'Create isolated .venv and install build dependencies first.' }
& '.venv\Scripts\python.exe' -m PyInstaller --noconfirm --onedir --name TRxYZ-TTS --collect-data trxyz_tts --hidden-import trxyz_tts.gui --hidden-import trxyz_tts.playback --hidden-import trxyz_tts.benchmark scripts/launcher.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
