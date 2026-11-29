param([string]$Python='python',[string]$CacheRoot='D:\Codex')
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$env:TEMP=Join-Path $CacheRoot 'temp'; $env:TMP=$env:TEMP
$env:PYINSTALLER_CONFIG_DIR=Join-Path $CacheRoot 'pyinstaller-config'
$env:PYTHONPYCACHEPREFIX=Join-Path $CacheRoot 'pycache-build'
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
& $Python -m PyInstaller --noconfirm --windowed --onedir --name Shiji --distpath (Join-Path $repo 'dist/windows') --workpath (Join-Path $repo 'build/windows') --specpath (Join-Path $repo 'build') (Join-Path $PSScriptRoot 'app.py')
if($LASTEXITCODE -ne 0){throw 'Build failed'}
