$ErrorActionPreference = 'Stop'
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
    throw 'Port 8000 is already in use. Stop the running backend before starting the MySQL backend.'
}
$env:SALESINTEL_DB_ENGINE = 'mysql'
$env:SALESINTEL_MYSQL_HOST = '127.0.0.1'
$env:SALESINTEL_MYSQL_DATABASE = 'salesintel_ai'
$env:SALESINTEL_MYSQL_USER = Read-Host 'MySQL username (press Enter for root)'
if ([string]::IsNullOrWhiteSpace($env:SALESINTEL_MYSQL_USER)) { $env:SALESINTEL_MYSQL_USER = 'root' }
$mysqlSecret = Read-Host 'MySQL password' -AsSecureString
$mysqlCredential = [System.Net.NetworkCredential]::new('', $mysqlSecret)
$env:SALESINTEL_MYSQL_PASSWORD = $mysqlCredential.Password
try {
    & "$PSScriptRoot\.venv\Scripts\python.exe" -m uvicorn main:app --app-dir "$PSScriptRoot\backend" --host 127.0.0.1 --port 8000 --no-access-log
} finally {
    Remove-Item Env:SALESINTEL_MYSQL_PASSWORD -ErrorAction SilentlyContinue
}
