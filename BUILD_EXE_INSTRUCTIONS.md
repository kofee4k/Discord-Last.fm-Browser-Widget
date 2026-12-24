# Build a Windows executable

Build on Windows. The app executable does not include the Chrome extension or native messaging host; install those separately using `browser_bridge/README.md`.

## Requirements

- Python 3.10 or newer
- Dependencies from `requirements.txt`
- PyInstaller

## Build

From the project directory, run:

```powershell
py -m pip install -r requirements.txt
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --name LastfmDiscordWidget discord_lastfm_tray.py
```

The executable is created at `dist/LastfmDiscordWidget.exe`. On first launch it creates `config.json` beside the executable and opens it in your default editor. Enter your Discord credentials and Last.fm username there. Keep `config.json` private; it contains the Discord bot token.

The browser bridge stores captures under `%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json`, so the executable can be moved without moving the capture file. Install the Chrome extension and native host once per Windows user.

## Start with Windows

Press `Win + R`, run `shell:startup`, then place a shortcut to the executable in the Startup folder.

## Русский

# Сборка приложения для Windows

Собирать нужно в Windows. Расширение Chrome и native messaging host не входят в exe; установи их отдельно по инструкции в `browser_bridge/README.md`.

## Требования

- Python 3.10 или новее
- Зависимости из `requirements.txt`
- PyInstaller

## Сборка

В PowerShell из папки проекта выполни:

```powershell
py -m pip install -r requirements.txt
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --name LastfmDiscordWidget discord_lastfm_tray.py
```

Готовый файл появится в `dist/LastfmDiscordWidget.exe`. При первом запуске рядом с exe создастся `config.json`, который откроется в редакторе. Укажи там имя Last.fm и Discord credentials. Не публикуй `config.json`: в нём хранится токен Discord-бота.

Снимки браузера хранятся отдельно в `%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json`, поэтому файл exe можно переместить. Расширение Chrome и native host нужно один раз установить для текущего пользователя Windows.

## Автозапуск Windows

Нажми `Win + R`, введи `shell:startup` и помести в открывшуюся папку ярлык на exe.
