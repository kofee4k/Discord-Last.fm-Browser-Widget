# Last.fm browser bridge
![SampleData](assets/ExtensionPreview1.png)
![SampleData](assets/ExtensionPreview2.png)

This Chrome extension reads the **currently visible DOM** of the main Last.fm user profile page only after the user presses its button. Do not capture from Library, Loved Tracks, or chart subpages: they may not contain the full profile data. The extension passes the extracted JSON to a small local C# Native Messaging host, which saves it at:

`%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json`

It does not ask for or read Last.fm passwords, cookies, or API keys. If Last.fm shows an anti-bot challenge in the tab, the extension reports that and stops.

## Install

1. Run `build-host.ps1` from Windows PowerShell 5.1. It compiles the local C# host into `host\dist\lastfm_widget_host.exe` using the .NET Framework compiler.
2. Open `chrome://extensions`, enable **Developer mode**, choose **Load unpacked**, and select this bundle's `extension` folder.
3. Copy the extension ID shown on its card.
![SampleData](assets/IDofExtension.png)
4. In PowerShell, run `install-host.ps1`, paste that ID, and allow the script to register the local host under your Windows user account.
5. Open your main profile page (`https://www.last.fm/user/USERNAME`) in Chrome, click the extension, then choose **Capture page data**. Do not use Library, Loved Tracks, or chart subpages.
6. Check `%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json` for the captured data.

## Captured fields

- page metadata, headings, selected period, visible text excerpt, likely profile statistics, and scrobbling date candidates;
- track, artist, and album rows and links visible on the main profile page, including counts/timestamps when exposed in the DOM;
- pagination links and chart snippets when they appear on the main profile page.

The collector stores up to 20 snapshots for one username. Re-capturing the same profile page replaces its previous snapshot. Last.fm changes its markup, so fields are best-effort. The bridge does not update Discord; the tray app reads the saved profile snapshot and sends the widget update.

## Remove

Remove the extension in `chrome://extensions`. To unregister the host, run:

```powershell
Remove-Item 'HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.kofee4k.lastfm_widget' -Recurse
Remove-Item "$env:LOCALAPPDATA\LastfmDiscordWidget" -Recurse
```
