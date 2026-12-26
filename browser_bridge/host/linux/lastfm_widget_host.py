#!/usr/bin/env python3
"""Linux Chrome Native Messaging host for the Last.fm Discord Widget."""

import json
import os
import re
import struct
import sys
import tempfile
from datetime import datetime, timezone
from urllib.parse import urlparse


MAX_MESSAGE_SIZE = 1_000_000
HOST_NAME = "com.kofee4k.lastfm_widget"


def read_exact(stream, count, allow_empty_eof=False):
    chunks = []
    remaining = count
    while remaining:
        chunk = stream.read(remaining)
        if not chunk:
            if allow_empty_eof and not chunks:
                return None
            raise EOFError("Unexpected end of native message.")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def write_reply(value):
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sys.stdout.buffer.write(struct.pack("<I", len(payload)))
    sys.stdout.buffer.write(payload)
    sys.stdout.buffer.flush()


def capture_file_path():
    return os.path.join(os.path.expanduser("~"), "LastfmDiscordWidget", "browser_profile.json")


def validate_profile(profile):
    if not isinstance(profile, dict) or profile.get("source") != "browser_dom":
        raise ValueError("Invalid profile payload.")

    username = str(profile.get("username") or "").strip()
    parsed_url = urlparse(str(profile.get("url") or ""))
    if (
        not username
        or parsed_url.scheme != "https"
        or parsed_url.netloc.casefold() != "www.last.fm"
        or not re.fullmatch(r"/user/[^/]+/?", parsed_url.path, re.IGNORECASE)
    ):
        raise ValueError("Only main Last.fm user profile pages are accepted.")
    return username


def read_previous_pages(destination, username):
    if not os.path.isfile(destination):
        return []
    try:
        with open(destination, "r", encoding="utf-8-sig") as handle:
            previous = json.load(handle)
        if str(previous.get("username", "")).casefold() != username.casefold():
            return []
        if isinstance(previous.get("pages"), list):
            return previous["pages"]
        if previous.get("source") == "browser_dom":
            return [previous]
    except (OSError, ValueError, TypeError):
        return []
    return []


def save_profile(profile):
    username = validate_profile(profile)
    destination = capture_file_path()
    directory = os.path.dirname(destination)
    os.makedirs(directory, exist_ok=True)

    pages = read_previous_pages(destination, username)
    capture_key = str(profile.get("capture_key") or profile.get("url"))
    existing_index = next(
        (
            index
            for index, page in enumerate(pages)
            if isinstance(page, dict)
            and str(page.get("capture_key") or page.get("url") or "") == capture_key
        ),
        None,
    )
    if existing_index is None:
        pages.append(profile)
    else:
        pages[existing_index] = profile
    pages = pages[-20:]

    collection = {
        "source": "browser_dom_collection",
        "username": username,
        "updated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "page_count": len(pages),
        "pages": pages,
    }

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=directory, delete=False, suffix=".tmp"
        ) as handle:
            temporary_path = handle.name
            json.dump(collection, handle, ensure_ascii=False, separators=(",", ":"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, destination)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)

    return {"ok": True, "path": destination, "page_count": len(pages)}


def handle_message(message):
    if not isinstance(message, dict) or message.get("type") != "SAVE_PROFILE":
        raise ValueError("Unsupported message.")
    return save_profile(message.get("profile"))


def main():
    source = sys.stdin.buffer
    header = read_exact(source, 4, allow_empty_eof=True)
    if header is None:
        return 0
    message_size = struct.unpack("<I", header)[0]
    if message_size > MAX_MESSAGE_SIZE:
        write_reply({"ok": False, "error": "Native message too large."})
        return 0

    try:
        message = json.loads(read_exact(source, message_size).decode("utf-8"))
        reply = handle_message(message)
    except Exception as error:
        reply = {"ok": False, "error": str(error)}
    write_reply(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
