$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$localPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$workspacePython = Join-Path $PSScriptRoot '..\..\work\venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $localPython)) {
    if (Test-Path -LiteralPath $workspacePython) {
        $localPython = (Resolve-Path -LiteralPath $workspacePython).Path
    } else {
        py -3.12 -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.12, then run this script again.' }
        & $localPython -m pip install -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    }
}
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
    Write-Host 'Save your free Google API key in .env. Keep billing disabled.'
}
Write-Host 'Open http://127.0.0.1:4178 in Chrome or Edge. Close this terminal to stop the app.'
& $localPython -m uvicorn server:app --host 127.0.0.1 --port 4178
