#!/usr/bin/env pwsh
# PowerShell wrapper for the regression test.
#
# Usage:
#   ./screenshots/run_regression.ps1                         # quick DOM-only run
#   ./screenshots/run_regression.ps1 -PixelDiff               # full pixel diff
#   ./screenshots/run_regression.ps1 -UpdateBaselines         # record bodyLen baselines
#   ./screenshots/run_regression.ps1 -UpdatePixelBaselines    # record pixel baselines
#   ./screenshots/run_regression.ps1 -Tabs overview,macro     # test specific tabs only
#
# Exit code: 0 = PASS, 1 = FAIL, 2 = setup error.
[CmdletBinding()]
param(
    [switch]$PixelDiff,
    [switch]$UpdateBaselines,
    [switch]$UpdatePixelBaselines,
    [switch]$NoScreenshots,
    [string]$Tabs = "",
    [string]$Url = "http://127.0.0.1:3000"
)

$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $repoRoot

Write-Host "Backend pre-flight..." -ForegroundColor Cyan
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:8002/api/assets" -UseBasicParsing -TimeoutSec 3
    Write-Host "  Backend: HTTP $($r.StatusCode) OK" -ForegroundColor Green
} catch {
    Write-Host "  Backend: NOT reachable ($($_.Exception.Message))" -ForegroundColor Red
    Write-Host "  Start backend first: cd backend && python -m uvicorn main:app --port 8002" -ForegroundColor Yellow
    exit 2
}

# Build the Python arg array. $Tabs may be a single "a,b,c" string or
# multiple values; split on comma so the user can pass either form.
$argArr = [System.Collections.ArrayList]::new()
if ($PixelDiff)            { [void]$argArr.Add("--pixel-diff") }
if ($UpdateBaselines)      { [void]$argArr.Add("--update-baselines") }
if ($UpdatePixelBaselines) { [void]$argArr.Add("--update-pixel-baselines") }
if ($NoScreenshots)        { [void]$argArr.Add("--no-screenshots") }
if ($Tabs -and $Tabs.Trim()) {
    [void]$argArr.Add("--tabs")
    foreach ($t in ($Tabs -split ',')) {
        $t = $t.Trim()
        if ($t) { [void]$argArr.Add($t) }
    }
}
[void]$argArr.Add("--url")
[void]$argArr.Add($Url)

Write-Host "Regression run: python screenshots/regression_test.py $($argArr -join ' ')" -ForegroundColor Cyan
python screenshots/regression_test.py @argArr
$exitCode = $LASTEXITCODE
if ($exitCode -eq 0) {
    Write-Host "Regression PASSED" -ForegroundColor Green
} else {
    Write-Host "Regression FAILED (exit=$exitCode)" -ForegroundColor Red
}
exit $exitCode
