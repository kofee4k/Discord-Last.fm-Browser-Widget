const button = document.querySelector("#send");
const status = document.querySelector("#status");
const webext = globalThis.browser ?? globalThis.chrome;

button.addEventListener("click", async () => {
  button.disabled = true;
  status.textContent = "Reading the open page…";
  try {
    const [tab] = await webext.tabs.query({ active: true, currentWindow: true });
    const pageUrl = tab?.url ? new URL(tab.url) : null;
    if (!tab?.id || pageUrl?.origin !== "https://www.last.fm" || !/^\/user\/[^/]+\/?$/.test(pageUrl.pathname)) {
      throw new Error("Open your main Last.fm profile page at www.last.fm/user/username. Library, Loved Tracks, and chart pages are not supported.");
    }
    let profile;
    try {
      profile = await webext.tabs.sendMessage(tab.id, { type: "READ_VISIBLE_PROFILE" });
    } catch (error) {
      if (!/Receiving end does not exist|Could not establish connection|Could not establish connection\. Receiving end does not exist/i.test(error.message || String(error))) throw error;
      await webext.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] });
      profile = await webext.tabs.sendMessage(tab.id, { type: "READ_VISIBLE_PROFILE" });
    }
    if (!profile || profile.error) throw new Error(profile?.error || "Could not read the page.");
    status.textContent = "Sending data to the app…";
    const response = await webext.runtime.sendMessage({ type: "SAVE_PROFILE", profile });
    if (!response?.ok) throw new Error(response?.error || "Could not send data to the app.");
    status.textContent = `Saved. Page: ${profile.page_kind}; tracks: ${profile.track_rows.length}, artists: ${profile.artist_rows.length}; captured pages: ${response.page_count}.`;
  } catch (error) {
    status.textContent = error.message || String(error);
  } finally {
    button.disabled = false;
  }
});
