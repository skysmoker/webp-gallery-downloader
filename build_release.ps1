[CmdletBinding()]
param(
    [string]$Version = "1.2.0"
)

$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$releaseRoot = Join-Path $projectRoot "release"
$iconPath = Join-Path $projectRoot "assets\icons\app.ico"
$versionInfoPath = Join-Path $projectRoot "assets\version_info.txt"
$mainScript = Join-Path $projectRoot "main.py"
$appName = "WebP Gallery Downloader"
$packageName = "WebP-Gallery-Downloader-$Version-windows-x64"
$packageRoot = Join-Path $releaseRoot $packageName
$archivePath = Join-Path $releaseRoot "$packageName.zip"

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Python environment not found: $python"
}

& $python -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name $appName `
    --icon $iconPath `
    --version-file $versionInfoPath `
    --add-data "$iconPath;assets\icons" `
    --distpath $releaseRoot `
    --workpath "build\release-work" `
    --specpath "build" `
    $mainScript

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

