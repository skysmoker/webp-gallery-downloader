# Установка WebP Gallery Downloader в профиль текущего пользователя.
# Запускать через install.bat двойным щелчком.

$ErrorActionPreference = 'Stop'

$source = Join-Path $PSScriptRoot 'WebP Gallery Downloader'
$target = Join-Path $env:LOCALAPPDATA 'Programs\WebP Gallery Downloader'
$exeName = 'WebP Gallery Downloader.exe'
$exe = Join-Path $target $exeName

if (-not (Test-Path -LiteralPath (Join-Path $source $exeName))) {
    Write-Host 'Не найден файл приложения рядом со скриптом установки.' -ForegroundColor Red
    Read-Host 'Нажмите Enter, чтобы закрыть окно'
    exit 1
}

# Закрываем экземпляр приложения текущего пользователя, чтобы файлы не были заняты.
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
Write-Host "Установлено в: $target" -ForegroundColor Green
Write-Host 'Ярлык добавлен на рабочий стол и в меню «Пуск».' -ForegroundColor Green

Start-Process -FilePath $exe
