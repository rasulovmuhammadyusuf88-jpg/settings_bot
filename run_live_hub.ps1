$ErrorActionPreference = "Stop"
$env:TEMP = "$env:LOCALAPPDATA\Temp"
$env:TMP  = "$env:LOCALAPPDATA\Temp"

Write-Host "1/2 Kerakli paketlar o'rnatilmoqda (--no-cache-dir, C disk tejash uchun)..." -ForegroundColor Cyan
python -m pip install --no-cache-dir -r requirements_live.txt

Write-Host "2/2 Tejam AI Live Bridge ishga tushmoqda: http://127.0.0.1:8000" -ForegroundColor Green
Start-Process "http://127.0.0.1:8000"
python -m uvicorn web_server:app --host 127.0.0.1 --port 8000
