Set-Location -LiteralPath $PSScriptRoot
python -m pip install --upgrade pip
python -m pip install playwright PyYAML PyMuPDF
python -m playwright install chromium
