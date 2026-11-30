[CmdletBinding()]
param(
    [string]$Version = "1.1.0"
)

$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$releaseRoot = Join-Path $projectRoot "release"
$appName = "WebP Gallery Downloader"
$packageName = "WebP-Gallery-Downloader-$Version-windows-x64"
$packageRoot = Join-Path $releaseRoot $packageName
$archivePath = Join-Path $releaseRoot "$packageName.zip"

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Python environment not found: $python"
}

& $python -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name $appName `
    --icon "assets\icons\app.ico" `
    --version-file "assets\version_info.txt" `
    --add-data "assets\icons\app.ico;assets\icons" `
    --distpath $releaseRoot `
    --workpath "build\release-work" `
    --specpath "build" `
    "main.py"

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller exited with code $LASTEXITCODE"
}

if (Test-Path -LiteralPath $packageRoot) {
    Remove-Item -LiteralPath $packageRoot -Recurse -Force
}

New-Item -ItemType Directory -Path $packageRoot | Out-Null
Copy-Item -LiteralPath (Join-Path $releaseRoot $appName) -Destination $packageRoot -Recurse
Copy-Item -LiteralPath "installer\install.bat", "installer\install.ps1" -Destination $packageRoot
Compress-Archive -LiteralPath $packageRoot -DestinationPath $archivePath -Force

Write-Host "Done: $archivePath" -ForegroundColor Green
