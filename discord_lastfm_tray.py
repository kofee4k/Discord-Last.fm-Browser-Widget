import os
import sys
import json
import time
import re
import threading
import subprocess
import traceback
from datetime import datetime
import requests

from PIL import Image, ImageDraw
import pystray



BASE_DIR = (
    os.path.dirname(os.path.abspath(sys.executable))
    if getattr(sys, "frozen", False)
    else os.path.dirname(os.path.abspath(__file__))
)
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
LOG_PATH = os.path.join(BASE_DIR, "error.log")
BROWSER_PROFILE_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "LastfmDiscordWidget",
    "browser_profile.json",
)

DEFAULT_CONFIG = {
    "lastfm_username": "",
    "browser_profile_path": BROWSER_PROFILE_PATH,
    "discord_application_id": "",
    "discord_user_id": "",
    "discord_bot_token": "",
    "enabled": True,
}

DISCORD_API_URL = (
    "https://discord.com/api/v9/applications/{app_id}/users/{user_id}/identities/0/profile"
)

def load_config():
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG)
        return dict(DEFAULT_CONFIG)

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg)
    if any(key in cfg for key in ("lastfm_api_key", "lastfm_source", "update_interval_minutes")):
        save_config(merged)
    return merged


def save_config(cfg):
    cfg = dict(cfg)
    cfg.pop("lastfm_api_key", None)
    cfg.pop("lastfm_source", None)
    cfg.pop("update_interval_minutes", None)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def open_config_in_editor():
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG)

    if sys.platform.startswith("win"):
        os.startfile(CONFIG_PATH)
    elif sys.platform == "darwin":
        subprocess.run(["open", CONFIG_PATH])
    else:
        subprocess.run(["xdg-open", CONFIG_PATH])



def format_exception_details(e):
    details = traceback.format_exc()

    response = getattr(e, "response", None)
    if response is not None:
        try:
            details += f"\nResponse status: {response.status_code}"
            details += f"\nResponse body: {response.text}"
        except Exception:
            pass

    return details


def redact_secrets(text):
    text = re.sub(r'(api_key=)[^&\s"\'\\]+', r'\1***HIDDEN***', text)
    text = re.sub(r'(Bot\s+)[A-Za-z0-9_\-\.]+', r'\1***HIDDEN***', text)
    return text


def log_error(details):
    try:
        details = redact_secrets(details)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"\n[{timestamp}]\n{details}\n{'-' * 60}\n")
    except Exception:
        pass


def open_log_in_editor():
    if not os.path.exists(LOG_PATH):
        with open(LOG_PATH, "a", encoding="utf-8"):
            pass

    if sys.platform.startswith("win"):
        os.startfile(LOG_PATH)
    elif sys.platform == "darwin":
        subprocess.run(["open", LOG_PATH])
    else:
        subprocess.run(["xdg-open", LOG_PATH])



def _number_from_text(value):
    match = re.search(r"\d[\d,.]*", str(value or ""))
    return int(match.group(0).replace(",", "").replace(".", "")) if match else None


def _stat_from_candidates(candidates, labels):
    label_pattern = "|".join(sorted((re.escape(label) for label in labels), key=len, reverse=True))
    patterns = (
        re.compile(r"(?:^|[^A-Z])(?:" + label_pattern + r")\s*[:\-]?\s*([\d][\d,.]*)", re.I),
        re.compile(r"([\d][\d,.]*)\s+(?:" + label_pattern + r")(?:$|[^A-Z])", re.I),
    )
    # Prefer label -> value matches across the full candidate list. Otherwise a
    # chart row such as "52 scrobbles" can win before the profile total
    # "SCROBBLES 56,280" appears later in the page.
    for pattern in patterns:
        for candidate in candidates:
            text = str(candidate or "")
            match = pattern.search(text)
            if match:
                return _number_from_text(match.group(1))
    return None


def _text_section(text, heading, stop_headings):
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    start = next((i for i, line in enumerate(lines) if line.casefold() == heading.casefold()), None)
    if start is None:
        return []
    end = len(lines)
    stop_set = {value.casefold() for value in stop_headings}
    for i in range(start + 1, len(lines)):
        if lines[i].casefold() in stop_set:
            end = i
            break
    return lines[start + 1:end]


def _parse_artist_chart(page):
    text = page.get("visible_text_excerpt", "")
    lines = _text_section(text, "Top Artists", {"More artists", "Top Albums", "Top Tracks", "Listening Reports"})
    result = []
    for i, line in enumerate(lines):
        match = re.fullmatch(r"([\d][\d,.]*)\s+plays?", line, re.I)
        if match and i > 0:
            name = lines[i - 1]
            if name.casefold() not in {"sorted by:", "share this chart:", "chart settings", "last 7 days", "last 30 days"}:
                result.append({"name": name, "playcount": _number_from_text(match.group(1))})
    return result


def _parse_album_chart(page):
    text = page.get("visible_text_excerpt", "")
    lines = _text_section(text, "Top Albums", {"More albums", "Top Tracks", "Shoutbox", "Listening Reports"})
    result = []
    for i, line in enumerate(lines):
        match = re.fullmatch(r"([\d][\d,.]*)\s+plays?", line, re.I)
        if match and i >= 2:
            result.append({
                "name": lines[i - 2],
                "artist": lines[i - 1],
                "playcount": _number_from_text(match.group(1)),
            })
    if not result:
        for item in page.get("album_rows", []):
            name = item.get("album") or item.get("track")
            if name:
                result.append({"name": name, "artist": item.get("artist") or "", "playcount": _number_from_text(item.get("count"))})
    return result


def _parse_track_chart(page):
    result = []
    seen = set()
    for item in page.get("track_rows", []):
        name = item.get("track")
        artist = item.get("artist") or ""
        count = _number_from_text(item.get("count"))
        key = (artist.casefold(), str(name or "").casefold())
        if name and count is not None and key not in seen:
            seen.add(key)
            result.append({"name": name, "artist": artist, "playcount": count})
    return sorted(result, key=lambda item: item["playcount"], reverse=True)


def _selected_chart_period(page, chart_kind):
    control_fragment = f"chart_range_top_{chart_kind}"
    for item in page.get("selected_period", []):
        control = str(item.get("control", "")).casefold()
        if control_fragment in control:
            value = str(item.get("value", "")).strip()
            if re.search(r"overall|all\s*time", value, re.I):
                return "All time"
            match = re.search(r"(\d+)\s*days?", value, re.I)
            if match:
                return match.group(1)
            named_periods = {
                "last week": "7",
                "last month": "30",
                "last 3 months": "90",
                "last 6 months": "180",
                "last year": "365",
            }
            return named_periods.get(value.casefold(), value or None)
    return None


def _period_caption(kind, period):
    label = "top album" if kind == "album" else "top track"
    if period is None:
        return label
    if str(period).casefold() in {"all time", "overall"}:
        return f"{label} of all time"
    days = _number_from_text(period)
    if days is not None:
        return f"{label} in {days} days"
    return f"{label} in {period}"


def _format_scrobbling_date(candidates):
    formats = ("%d %b %Y", "%d %B %Y", "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y")
    date_pattern = re.compile(
        r"\b(?:\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}-\d{1,2}-\d{4}|\d{1,2}/\d{1,2}/\d{4})\b"
    )
    for candidate in candidates:
        match = date_pattern.search(str(candidate or ""))
        if not match:
            continue
        for date_format in formats:
            try:
                return datetime.strptime(match.group(0), date_format).strftime("%d-%m-%Y")
            except ValueError:
                continue
    return None


def fetch_browser_stats(cfg):
    snapshot_path = os.path.expandvars(cfg.get("browser_profile_path") or BROWSER_PROFILE_PATH)
    if not os.path.isfile(snapshot_path):
        raise FileNotFoundError(f"Browser snapshot not found: {snapshot_path}")
    with open(snapshot_path, "r", encoding="utf-8-sig") as f:
        collection = json.load(f)

    if collection.get("source") == "browser_dom":
        pages = [collection]
    else:
        pages = collection.get("pages", [])
    username = str(cfg.get("lastfm_username", "")).casefold()
    if username and str(collection.get("username", "")).casefold() != username:
        raise ValueError(f"Browser snapshot is for {collection.get('username')}, not {cfg.get('lastfm_username')}")
    if not pages:
        raise ValueError("Browser snapshot collection has no captured pages")

    def captured_at(page):
        return str(page.get("captured_at", ""))

    profile_pages = [page for page in pages if page.get("page_kind") == "profile" or "/library/" not in str(page.get("url", ""))]
    profile = max(profile_pages or pages, key=captured_at)
    chart_candidates = [page for page in pages if "Top Tracks" in str(page.get("visible_text_excerpt", ""))]
    chart_page = max(chart_candidates or [profile], key=captured_at)

    candidates = profile.get("stats_candidates", [])
    scrobbles = _stat_from_candidates(candidates, ["scrobbles"])
    artists = _stat_from_candidates(candidates, ["artists"])
    loved_tracks = _stat_from_candidates(candidates, ["loved tracks"])
    date_of_scrobbling = _format_scrobbling_date(profile.get("registration_candidates", []))

    top_tracks = _parse_track_chart(chart_page)
    top_artists = _parse_artist_chart(chart_page)
    top_albums = _parse_album_chart(chart_page)
    selected_period = next((
        item.get("value") for item in chart_page.get("selected_period", [])
        if re.search(r"overall|all time|last|week|month|year|days", str(item.get("value", "")), re.I)
    ), None)
    album_period = _selected_chart_period(chart_page, "albums")
    track_period = _selected_chart_period(chart_page, "tracks")
    top_track = top_tracks[0] if top_tracks else None
    top_album = top_albums[0] if top_albums else None

    if scrobbles is None and artists is None and not top_track and not top_album:
        raise ValueError("No usable profile stats or charts found in the browser snapshot")
    return {
        "scrobbles": scrobbles,
        "artists": artists,
        "date_of_scrobbling": date_of_scrobbling,
        "loved_tracks": loved_tracks,
        "top_track": f"{top_track['artist']} - {top_track['name']}" if top_track else None,
        "top_album": f"{top_album['artist']} - {top_album['name']}" if top_album else None,
        "top_artists": top_artists,
        "chart_period": selected_period,
        "album_period": album_period,
        "track_period": track_period,
    }


def format_compact(number):
    if number is None or number == "":
        return "—"
    number = int(number)
    if number < 1000:
        return str(number)
    for unit, suffix in ((1_000_000_000, "B"), (1_000_000, "M"), (1_000, "k")):
        if number >= unit:
            value = number / unit
            formatted = f"{value:.1f}".rstrip("0").rstrip(".")
            return f"{formatted}{suffix}"
    return str(number)



def build_payload(stats):
    return {
        "data": {
            "dynamic": [
                {"type": 1, "name": "num of scrobbles", "value": format_compact(stats["scrobbles"])},
                {"type": 1, "name": "num of artists", "value": format_compact(stats["artists"])},
                {"type": 1, "name": "name of album", "value": stats.get("top_album") or "—"},
                {"type": 1, "name": "date of scrobbling", "value": stats.get("date_of_scrobbling") or "—"},
                {"type": 1, "name": "num of loved tracks", "value": format_compact(stats.get("loved_tracks"))},
                {"type": 1, "name": "name of song", "value": stats.get("top_track") or "—"},
                {"type": 1, "name": "num of days albums", "value": _period_caption("album", stats.get("album_period"))},
                {"type": 1, "name": "num of days track", "value": _period_caption("track", stats.get("track_period"))},
            ]
        }
    }


def update_discord_widget(cfg, payload):
    url = DISCORD_API_URL.format(
        app_id=cfg["discord_application_id"], user_id=cfg["discord_user_id"]
    )
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bot {cfg['discord_bot_token']}",
        "User-Agent": "DiscordBot (https://github.com/discord/discord-api-docs, 1.0.0)",
    }

    resp = requests.patch(url, headers=headers, json=payload, timeout=10)

    if resp.status_code == 429:
        retry_after = resp.json().get("retry_after", 5)
        time.sleep(retry_after)
        resp = requests.patch(url, headers=headers, json=payload, timeout=10)

    resp.raise_for_status()
    return resp


def config_is_complete(cfg):
    required = ["lastfm_username", "browser_profile_path", "discord_application_id", "discord_user_id", "discord_bot_token"]
    return all(cfg.get(key) for key in required)


def browser_snapshot_signature(cfg):
    path = os.path.expandvars(cfg.get("browser_profile_path") or BROWSER_PROFILE_PATH)
    try:
        stat = os.stat(path)
    except OSError:
        return None
    return stat.st_mtime_ns, stat.st_size



class Worker:
    def __init__(self, on_update=None):
        self.last_status = "Waiting for the first update..."
        self.last_error = None
        self.on_update = on_update
        self._stop_event = threading.Event()
        self._force_update_event = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        self._force_update_event.set()

    def force_update(self):
        self._force_update_event.set()

    def _run(self):
        last_snapshot_signature = None
        while not self._stop_event.is_set():
            cfg = load_config()
            signature = browser_snapshot_signature(cfg)
            capture_changed = signature is not None and signature != last_snapshot_signature
            force_update = self._force_update_event.is_set()
            self._force_update_event.clear()

            if cfg["enabled"] and config_is_complete(cfg):
                if capture_changed or force_update:
                    try:
                        stats = fetch_browser_stats(cfg)
                        payload = build_payload(stats)
                        update_discord_widget(cfg, payload)
                        self.last_error = None
                        scrobbles_label = f"{stats['scrobbles']:,}" if stats.get("scrobbles") is not None else "—"
                        period_label = f" ({stats['chart_period']})" if stats.get("chart_period") else ""
                        self.last_status = f"Updated: {scrobbles_label} scrobbles{period_label} | {stats.get('top_track') or '—'}"
                        if self.on_update:
                            self.on_update(f"Scrobbles: {scrobbles_label}")
                    except Exception as e:
                        self.last_error = str(e)
                        self.last_status = f"Error: {e}"
                        log_error(format_exception_details(e))
                        if self.on_update:
                            self.on_update("Discord Last.fm Widget — update error")
                else:
                    self.last_status = "Waiting for a new browser capture..."
            elif not cfg["enabled"]:
                self.last_status = "Push on new captures disabled"
                if self.on_update:
                    self.on_update("Discord Last.fm Widget — disabled")
            else:
                self.last_status = "Fill in config.json (Last.fm username and Discord credentials)"
                if self.on_update:
                    self.on_update("Discord Last.fm Widget — not configured")

            last_snapshot_signature = signature
            self._force_update_event.wait(timeout=0.5)


def make_icon_image(active=True):
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    color = (88, 101, 242, 255) if active else (128, 128, 128, 255)
    draw.ellipse((4, 4, size - 4, size - 4), fill=color)

    draw.ellipse((22, 34, 32, 44), fill="white")
    draw.rectangle((30, 16, 33, 39), fill="white")
    draw.ellipse((32, 12, 46, 24), fill="white")

    return img


def build_menu(worker: Worker, icon: pystray.Icon):
    cfg = load_config()

    def on_toggle_enabled(icon_, item):
        cfg_ = load_config()
        cfg_["enabled"] = not cfg_["enabled"]
        save_config(cfg_)
        worker.force_update()
        icon.icon = make_icon_image(active=cfg_["enabled"])
        icon.menu = build_menu(worker, icon)

    def on_force_update(icon_, item):
        worker.force_update()

    def on_open_config(icon_, item):
        open_config_in_editor()

    def on_open_log(icon_, item):
        open_log_in_editor()

    def on_quit(icon_, item):
        worker.stop()
        icon.stop()

    return pystray.Menu(
        pystray.MenuItem(lambda item: worker.last_status, None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(
            "Push on new captures",
            on_toggle_enabled,
            checked=lambda item: load_config()["enabled"],
        ),
        pystray.MenuItem("Update now", on_force_update),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Open settings (config.json)", on_open_config),
        pystray.MenuItem("Open error log (error.log)", on_open_log),
        pystray.MenuItem("Exit", on_quit),
    )


def main():
    cfg = load_config()

    if not config_is_complete(cfg):
        open_config_in_editor()

    icon = pystray.Icon(
        "discord_lastfm_widget",
        make_icon_image(active=cfg["enabled"]),
        "Discord Last.fm Widget",
    )

    def update_tooltip(text):
        icon.title = text

    worker = Worker(on_update=update_tooltip)
    worker.start()

    icon.menu = build_menu(worker, icon)
    icon.run()


if __name__ == "__main__":
    main()
