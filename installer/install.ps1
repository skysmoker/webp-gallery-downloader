# Install WebP Gallery Downloader into ProgramData.
# Launch this script through install.bat.

$ErrorActionPreference = 'Stop'

$source = Join-Path $PSScriptRoot 'WebP Gallery Downloader'
# ProgramData выбран вместо профиля пользователя: антивирусы ограничивают
# запись приложениям, запущенным из пользовательских каталогов.
$target = Join-Path $env:ProgramData 'WebP Gallery Downloader'
$exeName = 'WebP Gallery Downloader.exe'
$exe = Join-Path $target $exeName

if (-not (Test-Path -LiteralPath (Join-Path $source $exeName))) {
    Write-Host 'Application files were not found next to the installer.' -ForegroundColor Red
    Read-Host 'Press Enter to close'
    exit 1
}

# Close a running instance before replacing its files.
Get-Process -Name 'WebP Gallery Downloader' -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 800

# Повторяем удаление: Windows не сразу освобождает файлы закрытого процесса.
for ($attempt = 1; $attempt -le 5; $attempt++) {
    if (-not (Test-Path -LiteralPath $target)) { break }
    try {
        Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction Stop
    } catch {
        Start-Sleep -Milliseconds 700
    }
}

if (Test-Path -LiteralPath $target) {
    Write-Host 'Не удалось удалить предыдущую версию: закройте приложение и повторите.' -ForegroundColor Red
    Read-Host 'Press Enter to close'
    exit 1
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
