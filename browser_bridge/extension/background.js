const HOST = "com.kofee4k.lastfm_widget";

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message?.type !== "SAVE_PROFILE") return;
  if (sender.id !== chrome.runtime.id || !message.profile || message.profile.source !== "browser_dom") {
    sendResponse({ ok: false, error: "Invalid data source." });
    return;
  }
  let port;
  try {
    port = chrome.runtime.connectNative(HOST);
    port.onMessage.addListener(response => sendResponse(response));
    port.onDisconnect.addListener(() => {
      const error = chrome.runtime.lastError?.message;
      if (error) sendResponse({ ok: false, error: `The local bridge is unavailable: ${error}` });
    });
    port.postMessage({ type: "SAVE_PROFILE", profile: message.profile });
  } catch (error) {
    sendResponse({ ok: false, error: error.message || String(error) });
  }
  return true;
});
