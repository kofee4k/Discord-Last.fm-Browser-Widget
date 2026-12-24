# Last.fm browser bridge
![Widget preview](assets/ExtensionPreview1.png) 
![Widget preview](assets/ExtensionPreview2.png)

This Chrome extension reads the **currently visible DOM** of a Last.fm page only after the user presses its button. It passes the extracted JSON to a small local C# Native Messaging host, which saves it at:

`%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json`

It does not ask for or read Last.fm passwords, cookies, or API keys. If Last.fm shows an anti-bot challenge in the tab, the extension reports that and stops.

## Install

1. Run `build-host.ps1` from Windows PowerShell 5.1. It compiles the local C# host into `host\dist\lastfm_widget_host.exe` using the .NET Framework compiler.
2. Open `chrome://extensions`, enable **Developer mode**, choose **Load unpacked**, and select this bundle's `extension` folder.
3. Copy the extension ID shown on its card.
4. In PowerShell, run `install-host.ps1`, paste that ID, and allow the script to register the local host under your Windows user account.
5. Open a Last.fm profile or library page in Chrome, click the extension, then choose **Capture page data**.
6. Repeat on the loved tracks page and on the album and track chart pages. Select the period you want before capturing each chart. Captures are saved as separate pages in one JSON collection.
7. Check `%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json` for the captured data.

## Captured fields

- page metadata, headings, selected period, visible text excerpt, likely profile statistics, and scrobbling date candidates;
- track, artist, and album rows and links, including play counts/timestamps when exposed in the DOM;
- pagination links and chart section snippets to help identify the remaining markup.

The collector stores up to 20 distinct page snapshots for one username. An identical page snapshot is replaced; a different selected period or page content is kept separately. Last.fm changes its markup, so fields are best-effort. The bridge only captures content loaded in the current tab: for another period, choose it on Last.fm and capture again. It does not update Discord; the tray app reads the saved collection and sends the widget update.

## Remove

Remove the extension in `chrome://extensions`. To unregister the host, run:

```powershell
Remove-Item 'HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.kofee4k.lastfm_widget' -Recurse
Remove-Item "$env:LOCALAPPDATA\LastfmDiscordWidget" -Recurse
```
