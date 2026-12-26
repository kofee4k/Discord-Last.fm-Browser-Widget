# Discord Last.fm Widget
![Widget preview](assets/WidgetPreview.png)

A tray app with a Windows build and Linux source support that reads Last.fm information from the main profile page in Chrome or Firefox and updates a custom Discord profile widget. It does not use a Last.fm API key. The browser bridge captures visible page data only after you click its button.

## Features

- Reads profile totals, scrobbling start date, loved-track count, top track, and top album from the main Last.fm profile page.
- Sends eight named string fields to the Discord widget.
- Runs from the system tray and pushes an update whenever the browser extension saves a new capture.

## Quick start

1. Download or clone this repository. Install Python 3.10+ and run `pip install -r requirements.txt`.
2. Install the browser extension and native messaging host using [browser_bridge/README.md](browser_bridge/README.md). Chrome and Firefox are supported.
3. Open your main Last.fm profile page (`https://www.last.fm/user/USERNAME`) in Chrome or Firefox and capture it with the extension. Library, Loved Tracks, and chart subpages may not contain all the data.
4. Run `python discord_lastfm_tray.py` or launch the Windows app from `dist`. On first launch the app creates `config.json` and opens it. Fill in your Last.fm username and Discord application ID, user ID, and bot token. The capture path defaults to `%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json` on Windows and `~/LastfmDiscordWidget/browser_profile.json` on Linux.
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

Capture the main profile page again whenever you want to refresh Last.fm data. Each new capture triggers a Discord update immediately while the tray app is running. Discord credentials remain in the local `config.json`; do not commit that file.

## Build a Windows executable

See [BUILD_EXE_INSTRUCTIONS.md](BUILD_EXE_INSTRUCTIONS.md). The browser extension and native host are installed separately and are required even when using the packaged app.

## Linux browser bridge

Linux users can install the Chrome, Chromium, or Firefox native messaging host with the scripts in [browser_bridge](browser_bridge/README.md#linux-chrome-chromium-or-firefox). The Windows `.exe` and PowerShell installers do not run on Linux. Run the tray app from Python source there.

For a Firefox install that survives browser restarts, build and submit a signed unlisted XPI as described in [browser_bridge/README.md](browser_bridge/README.md#permanent-firefox-install).

## Repository layout

- `discord_lastfm_tray.py` — tray app and Discord updater
- `browser_bridge/` — cross-browser extension and native messaging host source
- `InfoRU.md` / `InfoEN.md` — detailed setup guides
- `config.example.json` — safe config template with empty credentials
- `assets/`, `icons/` — widget preview and app artwork

## Limitations

- Last.fm profile markup can change. Parsing is best-effort and only covers data visible on the captured main profile page.
- Discord widget editing and its update endpoint are experimental/undocumented and may change.
- The app must be running, and the computer awake, for widget updates.

## Resources
- [TroubleChute's Blog Post](https://hub.tcno.co/discord/widgets/)
- [TroubleChute's YouTube video on Widgets](https://www.youtube.com/watch?v=CzOAaizTn)
- [Chloe Cinders' Blog Post](https://chloecinders.com/blog/discord-widgets)
- [No Text To Speech's YouTube video on Widgets](https://www.youtube.com/watch?v=gYv7D83u7yQ)
- [Discord Developer Portal](https://discord.com/developers/applications)
