#!/usr/bin/env python3
"""Upload a video to the user's own YouTube channel (Data API v3, OAuth).

Requires  pip install google-api-python-client google-auth-oauthlib google-auth-httplib2
          An OAuth "Desktop app" client file (client_secret.json). See references/setup.md.

Safety defaults
  * Privacy is "private" unless told otherwise, so nothing goes live by accident.
  * "public" also needs --confirm-public. Pass it only after the channel owner
    has watched the video and said, in so many words, to publish it.
  * --dry-run validates everything and prints the request without contacting YouTube.
  * --from refuses a build folder that was already uploaded (upload.json), so a
    repeated command cannot post the same video twice.

Push a finished build folder (one command)
  python upload_youtube.py --from videos/<slug>/build --log research/log.md --dry-run
  The folder holds metadata.json plus video.mp4, and optionally description.txt,
  captions.srt, thumbnail.jpg|png. metadata.json keys: title, tags (list), category,
  language, channel (title or UC… id the upload must land on), privacy, publish_at,
  made_for_kids, synthetic_media, model_channel, topic. Flags on the command line win.

Or name every part yourself
  python upload_youtube.py --file build/video.mp4 --title "..." \
      --description-file build/description.txt --tags "khoa học,giải thích" \
      --language vi --thumbnail build/thumbnail.png --captions build/captions.srt
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

SCOPE_UPLOAD = "https://www.googleapis.com/auth/youtube.upload"
SCOPE_CAPTIONS = "https://www.googleapis.com/auth/youtube.force-ssl"  # captions.insert needs it
SCOPE_READONLY = "https://www.googleapis.com/auth/youtube.readonly"   # channels.list(mine) for --expect-channel
CONFIG_DIR = Path.home() / ".config" / "youtube-trend-studio"
DEFAULT_TOKEN = CONFIG_DIR / "token.json"


def fail(message: str) -> None:
    sys.exit(f"[upload] {message}")


def default_client_secrets() -> str:
    for path in (Path("client_secret.json"), CONFIG_DIR / "client_secret.json"):
        if path.exists():
            return str(path)
    return "client_secret.json"


def fill_from_build(args) -> dict:
    """--from: take what the build folder already holds. Flags given on the command line win."""
    folder = Path(args.from_dir)
    meta_path = folder / "metadata.json"
    if not meta_path.exists():
        fail(f"{meta_path} not found. Write metadata.json first (see SKILL.md, stage 5).")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    def first(*names: str) -> str | None:
        return next((str(folder / n) for n in names if (folder / n).exists()), None)

    args.file = args.file or first("video.mp4")
    if args.title is None:
        args.title = meta.get("title")
    if args.description is None and not args.description_file:
        args.description_file = first("description.txt")
        if not args.description_file:
            args.description = meta.get("description")
    if args.tags is None:
        tags = meta.get("tags") or []
        args.tags = ",".join(tags) if isinstance(tags, list) else str(tags)
    for key in ("category", "language", "privacy", "publish_at"):
        if getattr(args, key) is None:
            setattr(args, key, meta.get(key))
    if args.thumbnail is None:
        args.thumbnail = first("thumbnail.jpg", "thumbnail.png")
    if args.captions is None:
        args.captions = first("captions.srt")
    if args.made_for_kids is None:
        args.made_for_kids = bool(meta.get("made_for_kids", False))
    if args.synthetic_media is None:
        args.synthetic_media = bool(meta.get("synthetic_media", False))
    if args.expect_channel is None:
        args.expect_channel = meta.get("channel")
    if not args.file:
        fail(f"No video.mp4 in {folder}.")
    if not args.title:
        fail(f"{meta_path} has no title.")
    if not args.expect_channel:
        fail(f'Name the target channel: add "channel" to {meta_path} or pass --expect-channel. '
             "One Google account often owns several channels.")
    return meta


def require_publish_check(folder: Path) -> None:
    """--from only uploads a build that publish_check.py passed, and that has not changed since."""
    check = folder / "publish_check.json"
    how = f"Run publish_check.py {folder.parent} (add --check-only to keep hand-written fields), fix what it reports, then upload."
    if not check.exists():
        fail(f"{check} not found: the upload fields have not been checked. {how}")
    result = json.loads(check.read_text(encoding="utf-8"))
    if not result.get("passed"):
        fail(f"publish_check.py found errors in this build: {'; '.join(result.get('errors') or [])[:400]} {how}")
    stale = [n for n in ("video.mp4", "metadata.json", "description.txt")
             if (folder / n).exists() and (folder / n).stat().st_mtime > check.stat().st_mtime + 1]
    if stale:
        fail(f"{', '.join(stale)} changed after the last publish check. {how}")


def append_log(path: Path, meta: dict, title: str, result: dict) -> None:
    """One row per upload, so later runs avoid repeat topics and can compare results."""
    fresh = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    cells = [result["uploaded_at"][:10], result.get("channel") or "", meta.get("model_channel", ""),
             meta.get("topic", ""), title, result["url"], result["privacy"] or ""]
    with path.open("a", encoding="utf-8") as fh:
        if fresh:
            fh.write("| Date | Channel | Model channel | Topic | Title | Video | Privacy |\n"
                     "|---|---|---|---|---|---|---|\n")
        fh.write("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |\n")


def validate(args) -> dict:
    video = Path(args.file)
    if not video.exists():
        fail(f"Video not found: {video}")
    title = args.title.strip()
    if not title or len(title) > 100 or re.search(r"[<>]", title):
        fail("Title must be 1-100 characters and must not contain < or >.")
    description = args.description or ""
    if args.description_file:
        description = Path(args.description_file).read_text(encoding="utf-8")
    if len(description.encode("utf-8")) > 5000 or re.search(r"[<>]", description):
        fail("Description must be at most 5000 bytes and must not contain < or >.")
    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]
    if sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0) > 500:
        fail("Tags are too long: YouTube allows about 500 characters in total.")
    if args.privacy == "public" and not args.confirm_public:
        fail("Refusing to publish publicly without --confirm-public. Upload as private, let the "
             "channel owner review it, and only then publish.")
    if args.publish_at and args.privacy != "private":
        fail("--publish-at (scheduled release) only works with --privacy private.")
    if args.publish_at and not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)", args.publish_at):
        fail("--publish-at must be ISO 8601 with a time zone, e.g. 2026-12-01T19:00:00+07:00")
    for label, path, limit in (("Thumbnail", args.thumbnail, 2 * 1024 * 1024), ("Captions", args.captions, None)):
        if path:
            if not Path(path).exists():
                fail(f"{label} file not found: {path}")
            if limit and Path(path).stat().st_size > limit:
                fail(f"{label} is larger than 2 MB. Re-export it smaller (JPEG works well).")

    status = {
        "privacyStatus": args.privacy,
        "selfDeclaredMadeForKids": args.made_for_kids,
        "containsSyntheticMedia": args.synthetic_media,
        "embeddable": True,
    }
    if args.publish_at:
        status["publishAt"] = args.publish_at
    snippet = {"title": title, "description": description, "tags": tags, "categoryId": str(args.category)}
    if args.language:
        snippet["defaultLanguage"] = args.language
        snippet["defaultAudioLanguage"] = args.language
    return {"snippet": snippet, "status": status}


def credentials(client_secrets: Path, token_path: Path, scopes: list[str]):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if token_path.exists():
        saved = json.loads(token_path.read_text())
        if set(scopes) <= set(saved.get("scopes") or []):
            creds = Credentials.from_authorized_user_info(saved, saved.get("scopes"))
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            creds = None  # refresh tokens of apps in "Testing" mode expire after 7 days
    if not creds or not creds.valid:
        if not client_secrets.exists():
            fail(f"OAuth client file not found: {client_secrets}. See references/setup.md.")
        flow = InstalledAppFlow.from_client_secrets_file(str(client_secrets), scopes)
        print("[upload] A browser window will open. Sign in with the Google account that owns "
              "the channel and approve access.", file=sys.stderr)
        creds = flow.run_local_server(port=0, prompt="consent")
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json())
    try:
        os.chmod(token_path, 0o600)
    except OSError:
        pass
    return creds


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--from", dest="from_dir", metavar="BUILD_DIR",
                   help="push a build folder: reads metadata.json and video.mp4, description.txt, "
                   "captions.srt, thumbnail.jpg|png from it")
    p.add_argument("--again", action="store_true", help="with --from: upload even if upload.json says it went up")
    p.add_argument("--log", help="markdown table to append one row per upload, e.g. research/log.md")
    p.add_argument("--file")
    p.add_argument("--title")
    p.add_argument("--description")
    p.add_argument("--description-file")
    p.add_argument("--tags", help="comma-separated")
    p.add_argument("--category", help="YouTube category id (27 Education, the default; 28 Science & Tech, "
                   "24 Entertainment, 22 People & Blogs, 25 News, 26 Howto & Style)")
    p.add_argument("--language", default=None, help="language of title and audio, e.g. vi, en")
    p.add_argument("--privacy", choices=["private", "unlisted", "public"], help="default private")
    p.add_argument("--confirm-public", action="store_true", help="required together with --privacy public")
    p.add_argument("--publish-at", help="schedule a private video, ISO 8601 with time zone")
    p.add_argument("--thumbnail", help="1280x720 JPG/PNG under 2 MB")
    p.add_argument("--captions", help="SRT file to attach")
    p.add_argument("--made-for-kids", action="store_true", default=None, help="declare the video as made for kids")
    p.add_argument("--synthetic-media", action="store_true", default=None,
                   help="declare realistic altered or synthetic content (YouTube's disclosure label)")
    p.add_argument("--expect-channel", help="channel title or UC… id the token must belong to; the upload is "
                   "refused if it signs in to another channel (one Google account often owns several)")
    p.add_argument("--client-secrets", default=None,
                   help="OAuth client file (default: ./client_secret.json, then ~/.config/youtube-trend-studio/)")
    p.add_argument("--token", default=str(DEFAULT_TOKEN))
    p.add_argument("--dry-run", action="store_true", help="validate and print the request, upload nothing")
    p.add_argument("--skip-check", action="store_true",
                   help="with --from: upload although publish_check.py has not passed on this build")
    p.add_argument("--auth-check", action="store_true",
                   help="sign in, print which channel the token belongs to, upload nothing; with "
                   "--expect-channel it also fails when that is another channel")
    args = p.parse_args()

    if args.auth_check:
        try:
            from googleapiclient.discovery import build
        except ImportError:
            fail("Missing libraries: pip install google-api-python-client google-auth-oauthlib google-auth-httplib2")
        # Ask for every scope an upload can need, so the first real upload does not open the browser again.
        scopes = [SCOPE_UPLOAD, SCOPE_CAPTIONS, SCOPE_READONLY]
        client_secrets = Path(args.client_secrets or default_client_secrets())
        youtube = build("youtube", "v3", credentials=credentials(client_secrets, Path(args.token), scopes))
        mine = youtube.channels().list(part="snippet,statistics", mine=True).execute().get("items", [])
        found = [{"title": c["snippet"]["title"], "id": c["id"], "handle": c["snippet"].get("customUrl"),
                  "videos": c.get("statistics", {}).get("videoCount")} for c in mine]
        ok = None
        if args.expect_channel:
            want = unicodedata.normalize("NFC", args.expect_channel).strip().casefold()
            ok = any(want in (unicodedata.normalize("NFC", str(v)).strip().casefold()
                              for v in (c["title"], c["id"], c["handle"]) if v) for c in found)
        print(json.dumps({"auth_check": True, "token": args.token, "channels": found,
                          "expected": args.expect_channel, "match": ok}, ensure_ascii=False, indent=2))
        if ok is False:
            fail(f"The token belongs to another channel, not '{args.expect_channel}'. Delete {args.token} "
                 "and run --auth-check again, choosing the right channel in the browser.")
        return

    meta: dict = {}
    record: Path | None = None
    if args.from_dir:
        meta = fill_from_build(args)
        record = Path(args.from_dir) / "upload.json"
        if not args.skip_check:
            require_publish_check(Path(args.from_dir))
        if record.exists() and not args.again:
            prev = json.loads(record.read_text(encoding="utf-8"))
            fail(f"This build was already uploaded: {prev.get('url')} on {prev.get('uploaded_at')}. "
                 "Pass --again to upload a second copy.")
    elif not (args.file and args.title):
        p.error("give --from BUILD_DIR, or both --file and --title")
    args.privacy = args.privacy or "private"
    args.category = args.category or "27"
    args.made_for_kids = bool(args.made_for_kids)
    args.synthetic_media = bool(args.synthetic_media)
    args.client_secrets = args.client_secrets or default_client_secrets()

    body = validate(args)
    if args.dry_run:
        print(json.dumps({"dry_run": True, "file": args.file, "thumbnail": args.thumbnail,
                          "captions": args.captions, "channel": args.expect_channel,
                          "log": args.log, "request": body}, ensure_ascii=False, indent=2))
        return

    try:
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload
    except ImportError:
        fail("Missing libraries: pip install google-api-python-client google-auth-oauthlib google-auth-httplib2")

    scopes = [SCOPE_UPLOAD] + ([SCOPE_CAPTIONS] if args.captions else []) + ([SCOPE_READONLY] if args.expect_channel else [])
    youtube = build("youtube", "v3", credentials=credentials(Path(args.client_secrets), Path(args.token), scopes))

    if args.expect_channel:
        try:
            mine = youtube.channels().list(part="snippet", mine=True).execute().get("items", [])
        except HttpError as err:
            fail(f"Could not read the signed-in channel ({err.resp.status}); nothing was uploaded.")
        def norm(s: str) -> str:  # Vietnamese names may arrive with composed or decomposed accents
            return unicodedata.normalize("NFC", s).strip().casefold()

        want = norm(args.expect_channel)
        names = [f'{c["snippet"]["title"]} ({c["id"]})' for c in mine]
        if not any(want in (norm(c["id"]), norm(c["snippet"]["title"])) for c in mine):
            fail(f"The token belongs to {', '.join(names) or 'no channel'}, not '{args.expect_channel}'. "
                 f"Nothing was uploaded. Delete {args.token} and sign in again, choosing the right channel.")
        channel_name = names[0]
        print(f"[upload] Channel: {channel_name}", file=sys.stderr)
    else:
        channel_name = None

    media = MediaFileUpload(args.file, chunksize=8 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response, retries = None, 0
    while response is None:
        try:
            progress, response = request.next_chunk()
            if progress:
                print(f"[upload] {int(progress.progress() * 100)}%", file=sys.stderr)
        except HttpError as err:
            if err.resp.status in (500, 502, 503, 504) and retries < 6:
                retries += 1
                time.sleep(2 ** retries)
                continue
            fail(f"YouTube rejected the upload ({err.resp.status}): {err}")
        except (ConnectionError, TimeoutError, OSError) as err:
            if retries < 6:
                retries += 1
                time.sleep(2 ** retries)
                continue
            fail(f"Network error during upload: {err}")
    video_id = response["id"]
    warnings = []

    if args.thumbnail:
        try:
            youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(args.thumbnail)).execute()
        except HttpError as err:
            warnings.append(f"Thumbnail not set ({err.resp.status}). Custom thumbnails need a phone-verified "
                            "channel; set it by hand in YouTube Studio.")
    if args.captions:
        try:
            youtube.captions().insert(
                part="snippet",
                body={"snippet": {"videoId": video_id, "language": args.language or "en", "name": "", "isDraft": False}},
                media_body=MediaFileUpload(args.captions, mimetype="application/octet-stream"),
            ).execute()
        except HttpError as err:
            warnings.append(f"Captions not attached ({err.resp.status}); upload the SRT in YouTube Studio.")

    actual = response.get("status", {}).get("privacyStatus")
    if actual != args.privacy:
        warnings.append(f"Requested privacy '{args.privacy}' but YouTube set '{actual}'. Unaudited API projects "
                        "have uploads locked to private; see references/setup.md.")
    result = {
        "video_id": video_id,
        "url": f"https://youtu.be/{video_id}",
        "studio": f"https://studio.youtube.com/video/{video_id}/edit",
        "channel": channel_name,
        "privacy": actual,
        "scheduled_for": args.publish_at,
        "uploaded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "warnings": warnings,
    }
    if record:
        record.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.log:
        append_log(Path(args.log), meta, body["snippet"]["title"], result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
