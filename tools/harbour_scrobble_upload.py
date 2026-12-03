#!/usr/bin/env python3
"""Upload the iPod's /.scrobbler.log to Last.fm, then archive it on this computer.

Usage:
  python3 tools/harbour_scrobble_upload.py                 # finds /Volumes/IPOD
  python3 tools/harbour_scrobble_upload.py --log PATH --dry-run
  python3 tools/harbour_scrobble_upload.py --auto          # quiet, for launchd (see harbour_scrobble_install.sh)

First run asks for a Last.fm API key and secret (https://www.last.fm/api/account/create)
and your Last.fm login, then stores only the session key in
~/.config/harbour-scrobbler.json. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import getpass
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://ws.audioscrobbler.com/2.0/"
CONFIG = Path.home() / ".config" / "harbour-scrobbler.json"
STATE = Path.home() / ".config" / "harbour-scrobbler-state.json"
LOCK = Path.home() / ".config" / "harbour-scrobbler.lock"
ARCHIVE = Path.home() / "Music" / "iPod scrobbles"
BATCH = 50
MAX_AGE = dt.timedelta(days=14)  # Last.fm ignores older scrobbles.
DEFAULT_VOLUMES = ["/Volumes/IPOD", "/media/IPOD", "/run/media/" + os.environ.get("USER", "") + "/IPOD"]


def sign(params: dict, secret: str) -> str:
    raw = "".join(k + str(params[k]) for k in sorted(params) if k not in ("format", "callback"))
    return hashlib.md5((raw + secret).encode("utf-8")).hexdigest()


def call(params: dict, secret: str) -> dict:
    params = dict(params)
    params["api_sig"] = sign(params, secret)
    params["format"] = "json"
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(API, data=data, headers={"User-Agent": "harbour-scrobbler/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if "error" in body:
        raise RuntimeError(f"Last.fm error {body['error']}: {body.get('message')}")
    return body


def load_config() -> dict:
    if CONFIG.exists():
        return json.loads(CONFIG.read_text())
    print("Set up Last.fm once. Create an API account at https://www.last.fm/api/account/create")
    cfg = {"api_key": input("API key: ").strip(), "secret": input("Shared secret: ").strip()}
    user = input("Last.fm username: ").strip()
    pw = getpass.getpass("Last.fm password (not stored): ")
    body = call({"method": "auth.getMobileSession", "username": user, "password": pw,
                 "api_key": cfg["api_key"]}, cfg["secret"])
    cfg["session"] = body["session"]["key"]
    cfg["user"] = body["session"]["name"]
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2))
    os.chmod(CONFIG, 0o600)
    print(f"Signed in as {cfg['user']}.")
    return cfg


def parse_log(text: str, local_tz=None):
    """Return (tz, entries). UNKNOWN timestamps are the iPod's local clock read as UTC."""
    tz = "UNKNOWN"
    entries = []
    for line in text.splitlines():
        if line.startswith("#TZ/"):
            tz = line[4:].strip()
            continue
        if not line or line.startswith("#"):
            continue
        f = line.split("\t")
        if len(f) < 7 or f[5] != "L":
            continue
        ts = int(f[6])
        if tz != "UTC":
            naive = dt.datetime.fromtimestamp(ts, dt.timezone.utc).replace(tzinfo=None)
            aware = naive.replace(tzinfo=local_tz) if local_tz else naive.astimezone()
            ts = int(aware.timestamp())
        entries.append({
            "artist": f[0], "album": f[1], "track": f[2],
            "trackNumber": f[3], "duration": f[4], "timestamp": ts,
            "mbid": f[7] if len(f) > 7 else "",
        })
    return tz, entries


def batch_params(batch, cfg):
    p = {"method": "track.scrobble", "api_key": cfg["api_key"], "sk": cfg["session"]}
    for i, e in enumerate(batch):
        for key, val in e.items():
            if val not in ("", None):
                p[f"{key}[{i}]"] = val
    return p


def entry_key(e) -> str:
    raw = f"{e['timestamp']}|{e['artist']}|{e['track']}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def load_sent() -> set:
    try:
        return set(json.loads(STATE.read_text()).get("sent", []))
    except (OSError, ValueError):
        return set()


def save_sent(sent: set):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({"sent": sorted(sent)}))


def notify(message: str):
    if sys.platform == "darwin":
        script = f'display notification {json.dumps(message)} with title "Last.fm"'
        subprocess.run(["osascript", "-e", script], check=False)


def find_log(arg, auto=False):
    if arg:
        return Path(arg)
    for vol in DEFAULT_VOLUMES:
        p = Path(vol) / ".scrobbler.log"
        if p.exists():
            return p
    if auto:
        return None
    sys.exit("No iPod found. Plug it in, or pass --log /path/to/.scrobbler.log")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--log")
    ap.add_argument("--dry-run", action="store_true", help="parse and report, upload nothing")
    ap.add_argument("--keep", action="store_true", help="leave the log on the iPod after upload")
    ap.add_argument("--auto", action="store_true",
                    help="run unattended: no prompts, macOS notifications, silent when no iPod")
    args = ap.parse_args()

    if args.auto:
        time.sleep(3)  # launchd fires as the volume mounts; give it a moment.
    log = find_log(args.log, args.auto)
    if log is None:
        return

    LOCK.parent.mkdir(parents=True, exist_ok=True)
    lock = open(LOCK, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return  # another run is already handling this mount

    tz, entries = parse_log(log.read_text(encoding="utf-8", errors="replace"))
    sent = load_sent()
    now = time.time()
    fresh = [e for e in entries if now - e["timestamp"] <= MAX_AGE.total_seconds()]
    stale = len(entries) - len(fresh)
    todo = [e for e in fresh if entry_key(e) not in sent]
    print(f"{len(entries)} plays in {log} (clock: {tz}). {len(todo)} to send"
          + (f", {stale} older than 14 days skipped" if stale else "")
          + (f", {len(fresh) - len(todo)} already sent" if len(todo) != len(fresh) else "") + ".")
    if not entries:
        return
    if args.dry_run:
        for e in todo[:10]:
            when = dt.datetime.fromtimestamp(e["timestamp"]).strftime("%b %d %H:%M")
            print(f"  {when}  {e['artist']} - {e['track']}")
        return

    accepted = ignored = 0
    if todo:
        if args.auto and not CONFIG.exists():
            notify("Run the Harbour uploader once in Terminal to sign in. Plays stay on the iPod.")
            return
        cfg = load_config()
        try:
            for i in range(0, len(todo), BATCH):
                batch = todo[i:i + BATCH]
                body = call(batch_params(batch, cfg), cfg["secret"])
                attr = body.get("scrobbles", {}).get("@attr", {})
                accepted += int(attr.get("accepted", 0))
                ignored += int(attr.get("ignored", 0))
                sent.update(entry_key(e) for e in batch)
                save_sent(sent)
        except (OSError, RuntimeError) as err:
            if accepted:
                notify(f"Sent {accepted} plays. The rest will go next time you plug in.")
            elif args.auto:
                notify("Couldn't reach Last.fm. Plays stay on the iPod and go next time.")
            if not args.auto:
                raise
            print(f"Upload stopped: {err}")
            return
        print(f"Sent {accepted} scrobbles to {cfg.get('user', 'Last.fm')}"
              + (f", {ignored} ignored." if ignored else "."))

    ARCHIVE.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
    shutil.copy2(log, ARCHIVE / f"scrobbler-{stamp}.log")
    if not args.keep:
        log.unlink()
        save_sent(set())
        print(f"Archived to {ARCHIVE} and cleared the iPod log.")
    if accepted:
        notify(f"Sent {accepted} {'play' if accepted == 1 else 'plays'} from the iPod"
               + (f" ({ignored} ignored)." if ignored else "."))


if __name__ == "__main__":
    main()
