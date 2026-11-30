$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$archive = Join-Path $root 'python-3.13.9-embed-amd64.zip'
$temp = Join-Path $root 'python.tmp'
$dest = Join-Path $root 'python'
try {
  if (Test-Path (Join-Path $dest 'python.exe')) { exit 0 }
  if (!(Test-Path $archive)) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.13.9/python-3.13.9-embed-amd64.zip' -OutFile "$archive.part"
    Move-Item "$archive.part" $archive -Force
  }
  if (Test-Path $temp) { Remove-Item $temp -Recurse -Force }
  Expand-Archive -LiteralPath $archive -DestinationPath $temp -Force
  $pth = Join-Path $temp 'python313._pth'
  if (!(Test-Path $pth)) { throw 'Invalid Python archive' }
  Add-Content -LiteralPath $pth -Value '..' -Encoding ASCII
  & (Join-Path $temp 'python.exe') -c 'import sqlite3, ssl, http.server, getpass, webbrowser, npc; print(sqlite3.sqlite_version)'
  if ($LASTEXITCODE -ne 0) { throw 'Python import test failed' }
  if (Test-Path $dest) { throw 'Existing incomplete python folder: rename it and retry' }
  Move-Item $temp $dest
  exit 0
} catch { Write-Host $_ -ForegroundColor Red; exit 1 }
