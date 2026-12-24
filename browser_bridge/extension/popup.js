const button = document.querySelector("#send");
const status = document.querySelector("#status");

button.addEventListener("click", async () => {
  button.disabled = true;
  status.textContent = "Reading the open page…";
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id || !tab.url?.startsWith("https://www.last.fm/user/")) {
      throw new Error("First, open a Last.fm profile at www.last.fm/user/…");
    }
    let profile;
    try {
      profile = await chrome.tabs.sendMessage(tab.id, { type: "READ_VISIBLE_PROFILE" });
    } catch (error) {
      if (!/Receiving end does not exist|Could not establish connection/i.test(error.message || String(error))) throw error;
      await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] });
      profile = await chrome.tabs.sendMessage(tab.id, { type: "READ_VISIBLE_PROFILE" });
    }
    if (!profile || profile.error) throw new Error(profile?.error || "Could not read the page.");
    status.textContent = "Sending data to the app…";
    const response = await chrome.runtime.sendMessage({ type: "SAVE_PROFILE", profile });
    if (!response?.ok) throw new Error(response?.error || "Could not send data to the app.");
    status.textContent = `Saved. Page: ${profile.page_kind}; tracks: ${profile.track_rows.length}, artists: ${profile.artist_rows.length}; captured pages: ${response.page_count}.`;
  } catch (error) {
    status.textContent = error.message || String(error);
  } finally {
    button.disabled = false;
  }
});
