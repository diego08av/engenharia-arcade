param([switch]$SkipTests)
$ErrorActionPreference = 'Stop'
$pythonArcade = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonArcade)) { $pythonArcade = 'python' }
$scriptArcade = Join-Path $PSScriptRoot 'build_release.py'
if ($SkipTests) { & $pythonArcade $scriptArcade --skip-tests }
else { & $pythonArcade $scriptArcade }
if ($LASTEXITCODE -ne 0) { throw 'Falha no build ou na validacao do executavel.' }
