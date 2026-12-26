const HOST = "com.kofee4k.lastfm_widget";
const webext = globalThis.browser ?? globalThis.chrome;

webext.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message?.type !== "SAVE_PROFILE") return;
  if (sender.id !== webext.runtime.id || !message.profile || message.profile.source !== "browser_dom") {
    sendResponse({ ok: false, error: "Invalid data source." });
    return;
  }
  let port;
  try {
    port = webext.runtime.connectNative(HOST);
    port.onMessage.addListener(response => sendResponse(response));
    port.onDisconnect.addListener(() => {
      const error = webext.runtime.lastError?.message || port.error?.message;
      if (error) sendResponse({ ok: false, error: `The local bridge is unavailable: ${error}` });
    });
    port.postMessage({ type: "SAVE_PROFILE", profile: message.profile });
  } catch (error) {
    sendResponse({ ok: false, error: error.message || String(error) });
  }
  return true;
});
