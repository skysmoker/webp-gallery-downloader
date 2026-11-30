# Install WebP Gallery Downloader for the current user.
# Launch this script through install.bat.

$ErrorActionPreference = 'Stop'

$source = Join-Path $PSScriptRoot 'WebP Gallery Downloader'
$target = Join-Path $env:LOCALAPPDATA 'Programs\WebP Gallery Downloader'
$exeName = 'WebP Gallery Downloader.exe'
$exe = Join-Path $target $exeName

if (-not (Test-Path -LiteralPath (Join-Path $source $exeName))) {
    Write-Host 'Application files were not found next to the installer.' -ForegroundColor Red
    Read-Host 'Press Enter to close'
    exit 1
}

# Close a running instance before replacing its files.
Get-Process -Name 'WebP Gallery Downloader' -ErrorAction SilentlyContinue | Stop-Process -Force

if (Test-Path -LiteralPath $target) {
    Remove-Item -LiteralPath $target -Recurse -Force
}
New-Item -ItemType Directory -Path $target | Out-Null
Copy-Item -Path (Join-Path $source '*') -Destination $target -Recurse -Force

$desktop = [Environment]::GetFolderPath('Desktop')
$startMenu = Join-Path ([Environment]::GetFolderPath('Programs')) 'WebP Gallery Downloader'
New-Item -ItemType Directory -Path $startMenu -Force | Out-Null

$shell = New-Object -ComObject WScript.Shell
foreach ($folder in @($desktop, $startMenu)) {
    $link = $shell.CreateShortcut((Join-Path $folder 'WebP Gallery Downloader.lnk'))
    $link.TargetPath = $exe
    $link.WorkingDirectory = $target
    $link.IconLocation = "$exe,0"
    $link.Description = 'Скачивание WebP-галерей'
    $link.Save()
}

Write-Host ''
Write-Host "Installed to: $target" -ForegroundColor Green
Write-Host 'Shortcuts were added to the desktop and Start menu.' -ForegroundColor Green

Start-Process -FilePath $exe
