# Last.fm browser bridge
![ExtPrev1](assets/ExtensionPrev1.png)
![ExtPrev2](assets/ExtensionPrev2.png)

This browser extension reads the **currently visible DOM** of the main Last.fm user profile page only after the user presses its button. Do not capture from Library, Loved Tracks, or chart subpages: they may not contain the full profile data. It passes the extracted JSON to a local Native Messaging host (C# on Windows, Python on Linux), which saves it at:

Windows: `%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json`  
Linux: `~/LastfmDiscordWidget/browser_profile.json`

It does not ask for or read Last.fm passwords, cookies, or API keys. If Last.fm shows an anti-bot challenge in the tab, the extension reports that and stops.

## Chrome on Windows

1. Run `build-host.ps1` from Windows PowerShell 5.1. It compiles the local C# host into `host\dist\lastfm_widget_host.exe` using the .NET Framework compiler.
2. Open `chrome://extensions`, enable **Developer mode**, choose **Load unpacked**, and select this bundle's `extension` folder.
3. Copy the extension ID shown on its card.
![SampleData](assets/IDofExtension.png)
4. In PowerShell, run `install-host.ps1`, paste that ID, and allow the script to register the local host under your Windows user account.
5. Open your main profile page (`https://www.last.fm/user/USERNAME`) in Chrome, click the extension, then choose **Capture page data**. Do not use Library, Loved Tracks, or chart subpages.
6. Check `%LOCALAPPDATA%\LastfmDiscordWidget\browser_profile.json` for the captured data.

## Firefox on Windows

1. In Firefox, open `about:debugging#/runtime/this-firefox`, choose **Load Temporary Add-on**, and select `browser_bridge/extension/manifest.json`.
2. From this `browser_bridge` directory, run `install-host-firefox.ps1` in Windows PowerShell. It registers the Firefox native host using the extension ID declared in the manifest.
3. Open your main Last.fm profile page and choose **Capture page data** in the extension.

The Firefox temporary add-on is removed when Firefox closes. Load it again from `about:debugging` after restarting Firefox. The native host registration remains installed. A permanent Firefox installation requires a signed add-on package.

### Permanent Firefox install

Regular Firefox only installs add-ons signed by Mozilla. You can get a signed package without listing the extension publicly:

1. From the repository root, build an XPI package:

   ```powershell
   py browser_bridge\build-firefox-xpi.py
   ```

   The unsigned package is created in `browser_bridge\dist`.
2. Sign in to the [AMO Developer Hub](https://addons.mozilla.org/developers/) and submit the XPI using the **unlisted/self-distribution** option. Keep the existing add-on ID `lastfm-widget-bridge@kofee4k`.
3. Download the signed XPI from AMO. In Firefox, open `about:addons`, open the gear menu, and choose **Install Add-on From File**.
4. Install the native host for the same machine using `install-host-firefox.ps1` on Windows or `install-host-linux.sh firefox lastfm-widget-bridge@kofee4k` on Linux.

Unlisted means the add-on is signed but does not appear in the public AMO directory. Users can install it from the signed XPI. Updates must be signed and installed again unless you set up a self-hosted update URL.

## Linux (Chrome, Chromium, or Firefox)

The Linux native messaging host is a Python script, so no compiler or Last.fm API key is needed. Chrome and Chromium use their standard XDG configuration folders; Firefox uses `~/.mozilla/native-messaging-hosts`.

1. Load the extension in your browser: use `chrome://extensions` and **Load unpacked** for Chrome/Chromium, or `about:debugging#/runtime/this-firefox` and **Load Temporary Add-on** for Firefox.
2. From this `browser_bridge` directory, run the matching command:

   ```bash
   bash install-host-linux.sh chrome YOUR_CHROME_EXTENSION_ID
   bash install-host-linux.sh chromium YOUR_CHROMIUM_EXTENSION_ID
   bash install-host-linux.sh firefox lastfm-widget-bridge@kofee4k
   ```

3. Restart the browser, open your main Last.fm profile page, then click **Capture page data**.
4. Captures are saved to `~/LastfmDiscordWidget/browser_profile.json`, which matches the Python app's default Linux path.

The Python tray app must also be running on Linux to push captured data to Discord. There is no prebuilt Linux app binary in this repository; run the app from source with Python and its dependencies. The Windows `.exe` and PowerShell installers are not used on Linux. Firefox's temporary add-on must be loaded again after each browser restart.

To remove the Linux native host registration and script, run:

```bash
bash uninstall-host-linux.sh
```

This leaves the saved browser capture file untouched.

## Captured fields

- page metadata, headings, selected period, visible text excerpt, likely profile statistics, and scrobbling date candidates;
- track, artist, and album rows and links visible on the main profile page, including counts/timestamps when exposed in the DOM;
- pagination links and chart snippets when they appear on the main profile page.

The collector stores up to 20 snapshots for one username. Re-capturing the same profile page replaces its previous snapshot. Last.fm changes its markup, so fields are best-effort. The bridge does not update Discord; the tray app reads the saved profile snapshot and sends the widget update.

## Remove

Remove the extension in the browser's extension manager. To unregister the Windows Chrome host, run:

```powershell
Remove-Item 'HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.kofee4k.lastfm_widget' -Recurse
Remove-Item "$env:LOCALAPPDATA\LastfmDiscordWidget" -Recurse
```

For Firefox on Windows, run `uninstall-host-firefox.ps1`. On Linux, run `bash uninstall-host-linux.sh` to remove Chrome, Chromium, and Firefox native-host registrations.
