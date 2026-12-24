> [!NOTE]
>The original Last.fm API version is available in the [Discord-Last.fm-Widget repository](https://github.com/kofee4k/Discord-Last.fm-Widget).

# Discord Last.fm Widget
![Widget preview](assets/WidgetPreview.png)

A Windows tray app that reads Last.fm information from pages you open in Chrome and updates a custom Discord profile widget. It does not use a Last.fm API key. The browser bridge captures visible page data only after you click its button.

## Features

- Reads profile totals, scrobbling start date, and loved-track count from captured Last.fm pages.
- Reads top track, top album, and the selected chart periods from captured chart pages.
- Sends eight named string fields to the Discord widget.
- Runs from the system tray and updates on a configurable interval.

## Quick start

1. Download or clone this repository. Install Python 3.10+ and run `pip install -r requirements.txt`.
2. Install the Chrome extension and native messaging host using [browser_bridge/README.md](browser_bridge/README.md).
3. Open your Last.fm profile and chart pages in Chrome. Select the desired album and track periods and capture each page with the extension.
4. Run `python discord_lastfm_tray.py`. On first launch the app creates `config.json` and opens it. Fill in your Last.fm username and Discord application ID, user ID, and bot token. The browser capture path defaults to `%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json`.
5. In your Discord widget editor, create the eight string fields listed below. Use the exact names.

| Field name | Value |
|---|---|
| `num of scrobbles` | Total scrobbles, compacted (for example `56.3k`) |
| `num of artists` | Number of artists |
| `name of album` | Top album from the latest captured album chart |
| `date of scrobbling` | Start date as `DD-MM-YYYY` |
| `num of loved tracks` | Loved-track count |
| `name of song` | Top track from the latest captured track chart |
| `num of days albums` | Selected period, such as `top album in 30 days` or `top album of all time` |
| `num of days track` | Selected period, such as `top track in 7 days` or `top track of all time` |

Capture a fresh page whenever you want to refresh Last.fm data. The app can only send data present in the saved captures. Discord credentials remain in the local `config.json`; do not commit that file.

## Build a Windows executable

See [BUILD_EXE_INSTRUCTIONS.md](BUILD_EXE_INSTRUCTIONS.md). The Chrome extension and native host are installed separately and are required even when using the packaged app.

## Repository layout

- `discord_lastfm_tray.py` — tray app and Discord updater
- `browser_bridge/` — Chrome extension and native messaging host source
- `InfoRU.md` / `InfoEN.md` — detailed setup guides
- `config.example.json` — safe config template with empty credentials
- `assets/`, `icons/` — widget preview and app artwork

## Limitations

- Last.fm page markup can change. Parsing is best-effort and only covers data visible in captured pages.
- Discord widget editing and its update endpoint are experimental/undocumented and may change.
- The app must be running, and the computer awake, for scheduled widget updates.

## Resources
- [TroubleChute's Blog Post](https://hub.tcno.co/discord/widgets/)
- [TroubleChute's YouTube video on Widgets](https://www.youtube.com/watch?v=CzOAaizTn)
- [Chloe Cinders' Blog Post](https://chloecinders.com/blog/discord-widgets)
- [No Text To Speech's YouTube video on Widgets](https://www.youtube.com/watch?v=gYv7D83u7yQ)
- [Discord Developer Portal](https://discord.com/developers/applications)

