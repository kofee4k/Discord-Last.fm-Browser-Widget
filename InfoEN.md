## English

# Discord Last.fm Widget

A tray app with a Windows build and Linux source setup that reads stats from Last.fm (scrobbles, artists,
tracks, albums, top track, top album) and pushes them into
a custom Discord profile widget.

Lives in the system tray next to the clock.

### Features

- Sends a Discord update as soon as the browser saves a new capture
- Enable or disable pushes on new captures from the tray
- "Update now" button — force an update outside the schedule
- Tray icon tooltip showing your current scrobble count — quick way to
  check everything is working
- Numbers are automatically compacted (6443 → `6.4k`, 1,500,000 → `1.5M`)
- Settings live in a plain `config.json` next to the app

### Project files

| File | Purpose |
|---|---|
| `discord_lastfm_tray.py` | Main app (tray icon + background updater) |
| `config.json` | Local settings and Discord credentials (auto-created on first run; do not publish it) |
| `BUILD_EXE_INSTRUCTIONS.md` | How to build a `.exe` with PyInstaller |

### Installation

```
pip install pystray pillow requests
```

### Running

```
python discord_lastfm_tray.py
```

or without a console window:

```
pythonw discord_lastfm_tray.py
```

On first run, a `config.json` file is created next to the script and
opened automatically in your default editor — fill it in:

```json
{
  "lastfm_username": "",
  "discord_application_id": "",
  "discord_user_id": "",
  "discord_bot_token": "",
  "enabled": true
}
```

Save the file — the app picks up changes on the next cycle, no restart
needed.

#### Where to get these values

- **lastfm_username** — your Last.fm username
- **browser_profile_path** — optional extension JSON path; if omitted, Windows uses `%LOCALAPPDATA%\\LastfmDiscordWidget\\browser_profile.json` and Linux uses `~/LastfmDiscordWidget/browser_profile.json`
- **discord_application_id** — your application's ID from the Discord
  Developer Portal
- **discord_user_id** — your Discord User ID (Settings → Advanced →
  Developer Mode, then right-click your own profile → Copy User ID)
- **discord_bot_token** — the bot token from the Bot tab of your
  application in the Developer Portal

### Capture data through Chrome or Firefox

1. Install the Last.fm Browser Bridge from the `browser_bridge` folder, following the instructions for Chrome or Firefox.
2. Open your main Last.fm profile page (`https://www.last.fm/user/USERNAME`) in Chrome or Firefox and click **Capture page data**. Do not capture from Library, Loved Tracks, or separate chart pages; they may not contain the full profile stats.
3. The app reads only captured browser pages. A Last.fm API key is not required; if an older config still contains one, the app removes that setting when it next saves the config.
4. Scrobbles, artists, scrobbling start date, loved-track count, and available top track/album data are read from the main profile page.

The extension only captures when you click it. Each new capture of the main profile page triggers a Discord update while the tray app is running. Unique track/album totals are filled only when Last.fm explicitly exposes them; otherwise the widget shows `—`. Discord credentials are still required to update the widget.

### Linux browser bridge

Linux users can install the Python native messaging host for Chrome, Chromium, or Firefox by following the Linux section in `browser_bridge/README.md`. Run `discord_lastfm_tray.py` from Python on Linux; the packaged `.exe` and PowerShell host installers are Windows-only.

## Setting Up Fields in the Discord Widget Editor
 
The script sends data matched by the **exact field name** (`name`) you set in the widget editor. If the name doesn't match character-for-character (including case), that field simply won't update.
 
Create exactly these 8 fields in the editor (`Widget → Sample Data → Add Field`), **all with type `String`**:
 
| Field name — type it exactly like this | Type | What gets sent |
|---|---|---|
| `num of scrobbles` | String | Total scrobble count |
| `num of artists` | String | Number of unique artists |
| `name of album` | String | Top album for its selected period |
| `date of scrobbling` | String | Account/scrobbling start date, e.g. `15-04-2024` |
| `num of loved tracks` | String | Number of loved tracks |
| `name of song` | String | Top track for its selected period |
| `num of days albums` | String | For example, `top album in 30 days` or `top album of all time` |
| `num of days track` | String | For example, `top track in 7 days` or `top track of all time` |

![SampleData](assets/WidgetDataExample.png)
 
⚠️ Important:
- **All** fields must be type **String**, not Number — otherwise the data won't render (see "Known limitations")
- Field names are case-sensitive and must match `build_payload()` in `discord_lastfm_tray.py` exactly
- If you want to rename a field (e.g. `num of scrobbles` → `total scrobbles`), rename it **both** in the editor **and** in `build_payload()` — otherwise the link between them breaks

### Tray menu (right-click the icon)

- **Status** (top line, not clickable) — result of the last update:
  either a success summary or an error message
- **Push on new captures** — enable or disable pushes after a fresh browser capture
- **Update now** — trigger an update immediately, skipping the timer
- **Open settings (config.json)** — opens the settings file in your
  default editor
- **Exit** — closes the app

### Building a single .exe (optional)

Full details in `BUILD_EXE_INSTRUCTIONS.md`. Short version:

```
pip install pyinstaller
pyinstaller --onefile --windowed --name "LastfmDiscordWidget" discord_lastfm_tray.py
```

The resulting file will be at `dist/LastfmDiscordWidget.exe`. Keep
`config.json` in the same folder as the `.exe`.

### Auto-start with Windows

`Win + R` → `shell:startup` → drop the `.exe` there (or a shortcut to it,
if you're running it via `python`/`pythonw`).

### How it works

1. **Discord widgets v2** is an undocumented, experimental feature.
   Through an Application in the Developer Portal plus the
   `2026-03-widget-config-editor` experiment enabled via
   devtools, a visual widget editor becomes available where you define
   fields (type `String`/`Number` and a name)
2. Real data is pushed with a PATCH request to
   `https://discord.com/api/v9/applications/{app_id}/users/{user_id}/identities/0/profile`
   with a body like `{"data": {"dynamic": [{"type": 1, "name": "...", "value": "..."}]}}`
3. Whenever the browser bridge saves a new JSON snapshot, the app reads it and sends the values to the Discord endpoint

### Known limitations

- This relies on an undocumented, experimental Discord feature — it
  could be disabled or changed at any time without notice
- Numeric fields (`type: 2`, Number) don't seem to render correctly on
  some widget layouts — so every value in this project is sent as a
  string (`type: 1`) instead
- The app needs to be running (and your computer needs to stay awake)
  for the widget to keep updating. For 24/7 operation independent of
  your personal machine, consider moving the script to a VPS or a
  Raspberry Pi

### Resource usage

Very light: ~25–40 MB RAM, close to 0% CPU while idle (the script is
only active for a fraction of a second per update cycle, sleeping the
rest of the time), a few KB of network traffic per cycle.
