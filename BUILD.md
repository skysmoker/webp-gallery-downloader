# Сборка и выпуск версии

## Что требуется

- Windows 10 или новее, 64-разрядная версия;
- Python 3.12;
- виртуальное окружение `.venv` с зависимостями проекта;
- PyInstaller.

## Сборка

Из корня проекта выполните:

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\build_release.ps1
```

Скрипт создаёт каталог `release` и архив
`WebP-Gallery-Downloader-1.2.0-windows-x64.zip`.

## Проверка перед выпуском

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v -s tests -t .
.\release\WebP Gallery Downloader\WebP Gallery Downloader.exe
```

Проверьте запуск окна, выбор папки, предупреждения о незаполненных полях и
выгрузку на одной разрешённой тестовой странице.

## Публикация

1. Создайте GitHub Release с тегом `v1.2.0`.
2. Добавьте текст изменений из раздела `1.2.0` файла `CHANGELOG.md`.
3. Прикрепите созданный ZIP-архив как файл релиза.
4. Не прикрепляйте отдельный `.exe`: без каталога `_internal` он не запускается.

