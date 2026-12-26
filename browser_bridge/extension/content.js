function readProfile() {
  const url = new URL(location.href);
  const path = url.pathname.split("/").filter(Boolean);
  const username = decodeURIComponent(path[1] || "");
  const title = document.querySelector('meta[property="og:title"]')?.content || document.title || null;
  const description = document.querySelector('meta[property="og:description"]')?.content ||
    document.querySelector('meta[name="description"]')?.content || null;
  const avatar = document.querySelector('meta[property="og:image"]')?.content ||
    document.querySelector('meta[name="twitter:image"]')?.content ||
    document.querySelector('img[alt*="avatar" i], img[src*="avatar"]')?.src || null;
  const bodyText = document.body?.innerText || "";

  if (/client challenge|checking your browser|verify you are human/i.test(`${document.title}\n${bodyText.slice(0, 5000)}`)) {
    return { error: "Last.fm is showing a browser check in this tab instead of the profile page." };
  }

  const clean = value => (value || "").replace(/\s+/g, " ").trim();
  const getText = (root, selector) => clean(root.querySelector(selector)?.innerText || root.querySelector(selector)?.textContent || "") || null;
  const headings = [...document.querySelectorAll("h1,h2,h3,h4,[role=heading]")]
    .map(el => clean(el.innerText)).filter(Boolean).slice(0, 100);

  // Keep the text fragments that look like profile statistics. The previous
  // whole-page regex matched nearby numbers against the wrong labels.
  const statCandidates = [];
  const statPattern = /scrobbl|play(?:ed|count|s)?|artist|track|album|loved|member since|joined|registered|собира|прослуш|артист|трек|альбом|лайк|регистрац/i;
  for (const line of bodyText.split(/\n+/).map(clean)) {
    if (line && line.length <= 180 && statPattern.test(line)) statCandidates.push(line);
  }
  const statNodes = [...document.querySelectorAll('[class*="stat" i],[class*="metadata" i],[data-stat],[data-testid*="stat" i]')];
  for (const node of statNodes) {
    const text = clean(node.innerText);
    if (text && text.length <= 180 && statPattern.test(text) && !statCandidates.includes(text)) statCandidates.push(text);
  }

  const labeledStats = {};
  const labeledPatterns = [
    ["scrobbles", /([\d,.]+)\s*(?:scrobbles?|plays?|tracks?\s+played)|(?:scrobbles?|play(?:ed|count|s)?)[^\d]{0,30}([\d,.]+)/i],
    ["tracks", /([\d,.]+)\s+tracks?(?!\s+played)|(?:unique\s+)?tracks?[^\d]{0,30}([\d,.]+)/i],
    ["artists", /([\d,.]+)\s+artists?|artists?[^\d]{0,30}([\d,.]+)/i],
    ["albums", /([\d,.]+)\s+albums?|albums?[^\d]{0,30}([\d,.]+)/i],
    ["loved_tracks", /([\d,.]+)\s+(?:loved\s+)?tracks?\s+loved|loved\s+tracks?[^\d]{0,30}([\d,.]+)/i]
  ];
  for (const candidate of statCandidates) {
    for (const [key, pattern] of labeledPatterns) {
      const match = candidate.match(pattern);
      const value = match && (match[1] || match[2]);
      if (value && !labeledStats[key]) labeledStats[key] = value;
    }
  }

  const registrationCandidates = [];
  const registrationPattern = /(?:scrobbling\s+since|member\s+since|joined|registered(?:\s+on)?|на\s+last\.fm\s+с|скроббл(?:ю|инг)\s+с)[^\n|]{0,100}/ig;
  for (const match of bodyText.matchAll(registrationPattern)) registrationCandidates.push(clean(match[0]));
  for (const el of document.querySelectorAll("time[datetime],time[title],[data-registered],[itemprop='dateCreated'],[itemprop='datePublished']")) {
    const date = el.getAttribute("datetime") || el.getAttribute("title") || el.getAttribute("data-registered") || clean(el.textContent);
    if (date && !registrationCandidates.includes(date)) registrationCandidates.push(date);
  }

  const selectedPeriod = [];
  for (const select of document.querySelectorAll("select")) {
    const option = select.selectedOptions?.[0];
    const value = clean(option?.innerText || option?.value);
    if (value) selectedPeriod.push({ control: select.name || select.id || "select", value });
  }
  for (const el of document.querySelectorAll('[aria-selected="true"],[aria-pressed="true"],[role="tab"][aria-current="page"]')) {
    const value = clean(el.innerText || el.getAttribute("aria-label"));
    if (value) selectedPeriod.push({ control: el.getAttribute("role") || el.tagName.toLowerCase(), value });
  }

  const canonicalMusicLinks = [];
  const seenLinks = new Set();
  const trackLinks = [];
  const artistLinks = [];
  const albumLinks = [];
  for (const a of document.querySelectorAll('a[href*="/music/"]')) {
    const href = new URL(a.href, location.origin);
    if (href.hostname !== "www.last.fm" && href.hostname !== "last.fm") continue;
    const parts = href.pathname.split("/").filter(Boolean);
    if (parts[0] !== "music" || parts[1] === "+" || href.pathname.includes("/user/")) continue;
    const label = clean(a.innerText) || null;
    const key = `${href.pathname}${href.search}`;
    if (seenLinks.has(key)) continue;
    seenLinks.add(key);
    const item = { label, url: href.href };
    canonicalMusicLinks.push(item);
    if (parts.includes("_")) trackLinks.push(item);
    else if (parts.length === 2) artistLinks.push(item);
    else if (parts.length >= 3) albumLinks.push(item);
  }

  const rowSelector = '.chartlist-row, tr[data-track-name], [data-track-name], [data-artist-name]';
  const rowElements = [...document.querySelectorAll(rowSelector)];
  const trackRows = [];
  const artistRows = [];
  const albumRows = [];
  const seenRows = new Set();
  for (const row of rowElements) {
    const anchors = [...row.querySelectorAll('a[href*="/music/"]')];
    const dataTrack = row.getAttribute("data-track-name") || row.querySelector("[data-track-name]")?.getAttribute("data-track-name");
    const dataArtist = row.getAttribute("data-artist-name") || row.querySelector("[data-artist-name]")?.getAttribute("data-artist-name");
    const trackAnchor = anchors.find(a => new URL(a.href, location.origin).pathname.includes("/_/"));
    const artistAnchor = anchors.find(a => {
      const p = new URL(a.href, location.origin).pathname.split("/").filter(Boolean);
      return p[0] === "music" && p.length === 2;
    });
    const albumAnchor = anchors.find(a => {
      const p = new URL(a.href, location.origin).pathname.split("/").filter(Boolean);
      return p[0] === "music" && p.length >= 3 && !p.includes("_");
    });
    const track = clean(dataTrack || getText(row, '.chartlist-name a,[itemprop="name"], [data-track-name]') || trackAnchor?.innerText);
    const artist = clean(dataArtist || getText(row, '.chartlist-artist a,[itemprop="byArtist"] a,[data-artist-name]') || artistAnchor?.innerText);
    const album = clean(getText(row, '.chartlist-album a,[itemprop="inAlbum"] a') || albumAnchor?.innerText);
    const count = clean(getText(row, '.chartlist-bar span,.chartlist-count-bar,.chartlist-count,[data-playcount],time')) || null;
    const timeEl = row.querySelector("time");
    const time = timeEl?.getAttribute("datetime") || clean(timeEl?.innerText) || null;
    if (/^(play track|go to track in library|play)$/i.test(track) || /^(play track|go to track in library|play)$/i.test(artist)) continue;
    if (!track && !artist && !album) continue;
    const key = `${artist}|${track}|${album}|${time}|${count}`;
    if (seenRows.has(key)) continue;
    seenRows.add(key);
    const item = { artist: artist || null, track: track || null, album: album || null, count, time };
    if (track || trackAnchor) trackRows.push(item);
    else if (album || albumAnchor) albumRows.push(item);
    else artistRows.push(item);
  }

  const paginationLinks = [...document.querySelectorAll('a[href*="page="],.pagination a')]
    .map(a => ({ label: clean(a.innerText) || a.getAttribute("aria-label"), url: a.href }))
    .filter(item => item.url).slice(0, 100);
  const chartContainers = [...document.querySelectorAll('.chartlist,[data-chart],section[class*="chart"]')];
  const chartSummaries = chartContainers.map(container => {
    const parent = container.closest("section") || container.parentElement;
    const heading = clean(parent?.querySelector("h2,h3,h4,[role=heading]")?.innerText) || null;
    const rows = [...container.querySelectorAll(rowSelector)];
    return { heading, row_count: rows.length, text: clean(container.innerText).slice(0, 5000) };
  }).filter(item => item.row_count || item.text).slice(0, 30);
  let textHash = 2166136261;
  for (let i = 0; i < bodyText.length; i++) {
    textHash ^= bodyText.charCodeAt(i);
    textHash = Math.imul(textHash, 16777619) >>> 0;
  }
  const captureKey = `${url.pathname}${url.search}::${selectedPeriod.map(item => item.value).join("|")}::${textHash.toString(16)}`;

  if (!title && !bodyText.trim()) return { error: "No readable profile content was found on this page." };
  return {
    source: "browser_dom",
    username,
    url: location.href,
    page_kind: path.slice(2).join("/") || "profile",
    is_loved_tracks_page: /\/library\/loved(?:\/|$)/i.test(url.pathname),
    capture_key: captureKey,
    title,
    description,
    avatar,
    captured_at: new Date().toISOString(),
    headings,
    selected_period: selectedPeriod,
    stats: labeledStats,
    stats_candidates: [...new Set(statCandidates)].slice(0, 120),
    registration_candidates: [...new Set(registrationCandidates)].slice(0, 30),
    track_rows: trackRows.slice(0, 500),
    artist_rows: artistRows.slice(0, 500),
    album_rows: albumRows.slice(0, 500),
    recent_rows: trackRows.slice(0, 50),
    track_links: trackLinks.slice(0, 500),
    artist_links: artistLinks.slice(0, 300),
    album_links: albumLinks.slice(0, 300),
    music_links: canonicalMusicLinks.slice(0, 1000),
    chart_summaries: chartSummaries,
    pagination_links: paginationLinks,
    visible_text_excerpt: bodyText.slice(0, 30000)
  };
}

if (!globalThis.__lastfmBrowserBridgeListenerInstalled) {
  globalThis.__lastfmBrowserBridgeListenerInstalled = true;
(globalThis.browser ?? globalThis.chrome).runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message?.type === "READ_VISIBLE_PROFILE") sendResponse(readProfile());
  });
}
