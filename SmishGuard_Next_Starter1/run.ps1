$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$localPython = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$existingPython = Join-Path (Split-Path $PSScriptRoot -Parent) 'venv/Scripts/python.exe'
if (Test-Path -LiteralPath $localPython) {
    $taskPython = $localPython
} elseif (Test-Path -LiteralPath $existingPython) {
    $taskPython = $existingPython
} else {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python environment. Install Python 3.11 or newer.' }
    $taskPython = $localPython
}
& $taskPython -c 'import streamlit,requests,bs4,tldextract,dotenv'
if ($LASTEXITCODE -ne 0) {
    & $taskPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Review the pip output.' }
}
& $taskPython -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8502 --browser.gatherUsageStats false
exit $LASTEXITCODE
