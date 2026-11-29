#!/usr/bin/env python3
"""Assemble and hard-check the upload fields of one "Đo Thế Giới" video. Standard library only.

    publish_check.py videos/<slug>               assemble from publish.json, then check
    publish_check.py videos/<slug> --check-only  check the metadata.json and description.txt already in build/
    publish_check.py videos/<slug> --slot        print the next free release slot and exit

You write videos/<slug>/publish.json (fields in references/publish-rules.md). The script
writes build/metadata.json, build/description.txt and build/pinned_comment.txt, then checks
them against the channel's rules. A passing run leaves build/publish_check.json, which
upload_youtube.py requires. Errors stop the upload; warnings are for you to judge.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import subprocess
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

CHANNEL = "Đo Thế Giới"
ICT = timezone(timedelta(hours=7))
SLOT_HOUR = {"short": 12, "vertical": 19, "long": 18}       # Vietnam time; evidence in references/publish-rules.md
FORMATS = {"short": (1080, 1920), "vertical": (1080, 1920), "long": (1920, 1080)}
MAP_CREDIT = "Bản đồ dựng từ dữ liệu Natural Earth (public domain), dùng phép chiếu giữ đúng diện tích."
AI_CREDIT = "Ảnh minh hoạ trong video được tạo bằng AI và có gắn nhãn trên hình. Biểu đồ và bản đồ do kênh tự dựng."
SOURCES_HEAD = "Nguồn số liệu:"
CHAPTERS_HEAD = "Chương:"


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "").strip()


def fold(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", nfc(s).casefold())).strip()


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str):
        self.errors.append(msg)

    def warn(self, msg: str):
        self.warnings.append(msg)


# --------------------------------------------------------------------------- reading the video folder
def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"Missing {path}")
    except json.JSONDecodeError as err:
        sys.exit(f"{path} is not valid JSON: {err}")


def probe(video: Path) -> tuple[float, int, int]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", str(video)],
                         capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"ffprobe cannot read {video}")
    d = json.loads(out.stdout)
    return float(d["format"]["duration"]), int(d["streams"][0]["width"]), int(d["streams"][0]["height"])


def image_size(path: Path) -> tuple[int, int] | None:
    """Width and height of a PNG or JPEG without Pillow."""
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return None


def parse_chapters(text: str) -> list[tuple[int, str]]:
    out = []
    for line in text.splitlines():
        m = re.match(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s+(\S.*)$", line)
        if m:
            out.append((int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)), m.group(4).strip()))
    return out


def storyboard_facts(vd: Path) -> dict:
    sb = load_json(vd / "storyboard.json")
    scenes = sb.get("scenes") or []
    used = [str(s.get(k) or "") for s in scenes for k in ("image", "video")]
    return {"has_map": bool(sb.get("map")) or any(s.get("map") for s in scenes),
            "ai_images": sorted({u for u in used if "/ai/" in "/" + u}),
            "resolution": tuple(sb.get("resolution") or ())}


def other_titles(project: Path, vd: Path) -> dict[str, str]:
    """Titles of the channel's other videos: everything in research/log.md plus other build folders."""
    titles: dict[str, str] = {}
    log = project / "research/log.md"
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.startswith("|") and not set(line) <= set("|- "):
                for cell in (c.strip() for c in line.strip("|").split("|")):
                    if len(cell) > 15:
                        titles.setdefault(fold(cell), "research/log.md")
    for meta in project.glob("videos/*/build/metadata.json"):
        if meta.parent.parent.resolve() == vd.resolve():
            continue
        try:
            t = json.loads(meta.read_text(encoding="utf-8")).get("title")
        except Exception:
            continue
        if t:
            titles.setdefault(fold(t), f"videos/{meta.parent.parent.name}")
    return titles


def taken_slots(project: Path, vd: Path) -> set[str]:
    taken = set()
    for meta in project.glob("videos/*/build/metadata.json"):
        if meta.parent.parent.resolve() == vd.resolve():
            continue
        try:
            at = json.loads(meta.read_text(encoding="utf-8")).get("publish_at")
        except Exception:
            continue
        if at:
            try:
                taken.add(datetime.fromisoformat(at).astimezone(ICT).strftime("%Y-%m-%d %H"))
            except ValueError:
                pass
    return taken


def next_slot(fmt: str, project: Path, vd: Path, now: datetime | None = None) -> str:
    """The next release hour for this format at least 3 hours away that no other video holds."""
    now = (now or datetime.now(ICT)).astimezone(ICT)
    taken = taken_slots(project, vd)
    day = now.date()
    for _ in range(60):
        slot = datetime(day.year, day.month, day.day, SLOT_HOUR[fmt], 0, tzinfo=ICT)
        if slot - now >= timedelta(hours=3) and slot.strftime("%Y-%m-%d %H") not in taken:
            return slot.isoformat(timespec="seconds")
        day += timedelta(days=1)
    raise SystemExit("No free release slot in the next 60 days.")


# --------------------------------------------------------------------------- assembling
def assemble(vd: Path, project: Path, rep: Report) -> None:
    pub = load_json(vd / "publish.json")
    build = vd / "build"
    fmt = pub.get("format")
    if fmt not in FORMATS:
        sys.exit(f'publish.json: "format" must be one of {", ".join(FORMATS)}.')
    sb = storyboard_facts(vd)

    intro = [nfc(x) for x in (pub.get("intro") if isinstance(pub.get("intro"), list) else [pub.get("intro") or ""]) if nfc(x)]
    sources = [nfc(x) for x in pub.get("sources") or [] if nfc(x)]
    notes = [nfc(x) for x in pub.get("notes") or [] if nfc(x)]
    hashtags = [h if h.startswith("#") else "#" + h for h in (nfc(x) for x in pub.get("hashtags") or []) if h]
    for h in hashtags:
        if not re.fullmatch(r"#\w+", h):
            rep.error(f'Hashtag "{h}" must be one word of letters and digits (no spaces or punctuation).')

    parts = ["\n".join(intro)]
    chapters_file = build / "chapters.txt"
    chapters = parse_chapters(chapters_file.read_text(encoding="utf-8")) if chapters_file.exists() else []
    if fmt == "long" and chapters:
        parts.append(CHAPTERS_HEAD + "\n" + "\n".join(f"{t // 60:02d}:{t % 60:02d} {name}" for t, name in chapters))
    if sources:
        parts.append(SOURCES_HEAD + "\n" + "\n".join(f"- {s.lstrip('- ')}" for s in sources))
    credits = ([MAP_CREDIT] if sb["has_map"] or pub.get("maps") else []) + ([AI_CREDIT] if sb["ai_images"] else []) + notes
    if credits:
        parts.append("\n".join(credits))
    if hashtags:
        parts.append(" ".join(hashtags))
    description = "\n\n".join(p for p in parts if p.strip()) + "\n"

    publish_at = pub.get("publish_at")
    if publish_at == "next":
        publish_at = next_slot(fmt, project, vd)
    meta = {
        "title": nfc(pub.get("title", "")), "tags": [nfc(t) for t in pub.get("tags") or []],
        "category": int(pub.get("category", 27)), "language": "vi", "channel": CHANNEL,
        "privacy": pub.get("privacy", "private"), "publish_at": publish_at,
        "publish": "manual" if pub.get("publish") == "manual" else None,
        "made_for_kids": False, "synthetic_media": pub.get("synthetic_media"),
        "synthetic_reason": pub.get("synthetic_reason"), "format": fmt,
        "listen_closely": pub.get("listen_closely") or [],
        "model_channel": pub.get("model_channel"), "topic": pub.get("topic"),
    }
    meta = {k: v for k, v in meta.items() if v is not None}
    build.mkdir(parents=True, exist_ok=True)
    (build / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (build / "description.txt").write_text(description, encoding="utf-8")
    if pub.get("pinned_comment"):
        (build / "pinned_comment.txt").write_text(nfc(pub["pinned_comment"]) + "\n", encoding="utf-8")
    if not sources:
        rep.error('publish.json has no "sources": list each number\'s source in one short line (from sources.md).')


# --------------------------------------------------------------------------- checking
def check(vd: Path, project: Path, rep: Report, now: datetime | None = None) -> dict:
    build = vd / "build"
    meta = load_json(build / "metadata.json")
    desc_path = build / "description.txt"
    description = desc_path.read_text(encoding="utf-8") if desc_path.exists() else ""
    video = build / "video.mp4"
    now = now or datetime.now(ICT)
    E, Wn = rep.error, rep.warn

    if not video.exists():
        E("build/video.mp4 is missing: build the video first.")
        return {}
    duration, width, height = probe(video)
    fmt = meta.get("format") or ("long" if width > height else ("short" if duration <= 90 else "vertical"))
    sb = storyboard_facts(vd)

    # freshness: the video must be newer than everything it was built from
    for src in ("storyboard.json", "charts.json"):
        f = vd / src
        if f.exists() and f.stat().st_mtime > video.stat().st_mtime + 1:
            E(f"{src} changed after build/video.mp4 was rendered: rebuild the video, then run this again.")
    if not (build / "captions.srt").exists():
        E("build/captions.srt is missing.")

    # channel constants
    if nfc(meta.get("channel", "")) != CHANNEL:
        E(f'"channel" must be "{CHANNEL}", found "{meta.get("channel")}".')
    if meta.get("made_for_kids"):
        E('"made_for_kids" must be false: the channel does not make content for children.')
    if meta.get("language") != "vi":
        E('"language" must be "vi".')

    # title
    title = nfc(meta.get("title", ""))
    if not 1 <= len(title) <= 100 or re.search(r"[<>]", title):
        E(f"Title must be 1-100 characters without < or > (now {len(title)}).")
    plain = re.sub(r"#\w+", "", title).strip()
    if fmt == "short" and "#shorts" not in title.casefold():
        E('A Short\'s title must contain "#shorts".')
    if fmt != "short" and "#" in title:
        Wn("Hashtags in the title of a long video push the real title out of view; keep them in the description.")
    if fmt == "long" and len(title) > 70:
        Wn(f"Title is {len(title)} characters; search results cut it at about 60-70.")
    if fmt != "short" and "?" not in title and not re.match(r"(?i)^(tại sao|vì sao)", fold(title)):
        Wn("The channel's long titles are questions (\"Tại Sao…?\", \"Vì Sao…?\"); this one is not.")
    if plain and plain == plain.upper() and len(plain) > 12:
        Wn("Title is all capitals.")
    same = other_titles(project, vd).get(fold(title))
    if same:
        E(f"This title already exists in {same}: the channel must not repeat a topic.")

    # description
    if len(description.encode("utf-8")) > 5000 or re.search(r"[<>]", description):
        E("Description must be at most 5000 bytes and must not contain < or >.")
    lines = [ln for ln in description.splitlines()]
    first = next((ln for ln in lines if ln.strip()), "")
    if not first:
        E("Description is empty.")
    elif first.startswith("#") or fold(first) == fold(title):
        E("The description must open with one or two sentences on what the video delivers, not hashtags or the title again.")
    elif len(first) > 220:
        Wn(f"The first line of the description is {len(first)} characters; only about 100-150 show before \"more\".")
    if not re.search(r"(?im)^\s*nguồn", description):
        E('The description has no sources section (a line starting with "Nguồn"). The channel promises a source for every number.')
    else:
        after = description[re.search(r"(?im)^\s*nguồn", description).start():]
        if len(re.findall(r"(?m)^\s*[-•]\s*\S", after)) < 1:
            E("The sources section lists no source (lines starting with \"- \").")
    if sb["has_map"] and "natural earth" not in description.casefold():
        E("The video uses the channel's maps: credit Natural Earth in the description.")
    tags_in_desc = re.findall(r"(?<!\S)#[^\s#]+", description)
    if len(tags_in_desc) > 15:
        E(f"{len(tags_in_desc)} hashtags in the description: above 15 YouTube ignores all of them.")
    elif not tags_in_desc:
        Wn("No hashtag in the description; 2-3 help YouTube place the video.")
    elif len(tags_in_desc) > 5:
        Wn(f"{len(tags_in_desc)} hashtags; only the first three are shown above the title.")
    for h in tags_in_desc:
        if not re.fullmatch(r"#\w+", h):
            E(f"Hashtag {h} has punctuation; YouTube will not link it.")

    # tags
    tags = [nfc(t) for t in meta.get("tags") or []]
    if not 5 <= len(tags) <= 12:
        E(f"Give 5-12 tags (now {len(tags)}).")
    if len({fold(t) for t in tags}) < len(tags):
        E("Tags repeat.")
    budget = sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0)
    if budget > 500:
        E(f"Tags use {budget} of YouTube's 500 characters.")

    # format
    want = FORMATS[fmt]
    if (width, height) != want:
        E(f"A {fmt} video must be {want[0]}x{want[1]}; this one is {width}x{height}.")
    if fmt == "short":
        if duration > 180:
            E(f"{duration:.0f} s is too long for a Short (YouTube's limit is 3 minutes).")
        elif duration > 61:
            Wn(f"{duration:.0f} s: the channel's map Shorts run 45-60 s.")
    if fmt == "long":
        if duration < 240:
            Wn(f"{duration / 60:.1f} min is short for a long video (blueprints: 8-13 min).")
        ch = parse_chapters(description)
        if len(ch) < 3:
            E("A long video needs at least 3 chapters in the description (from build/chapters.txt).")
        else:
            if ch[0][0] != 0:
                E("The first chapter must start at 00:00.")
            gaps = [b[0] - a[0] for a, b in zip(ch, ch[1:])] + [duration - ch[-1][0]]
            if any(g < 10 for g in gaps):
                E("Every chapter must last at least 10 seconds, or YouTube ignores them all.")
            if ch[-1][0] >= duration:
                E("A chapter starts after the end of the video.")
        thumb = next((build / n for n in ("thumbnail.jpg", "thumbnail.png") if (build / n).exists()), None)
        if not thumb:
            E("A long video needs build/thumbnail.jpg or .png (1280x720).")
        else:
            if thumb.stat().st_size > 2 * 1024 * 1024:
                E("The thumbnail is larger than 2 MB.")
            size = image_size(thumb)
            if size and size != (1280, 720):
                E(f"The thumbnail must be 1280x720; it is {size[0]}x{size[1]}.")

    # AI images
    if sb["ai_images"]:
        if meta.get("synthetic_media") is None:
            E(f"The video uses {len(sb['ai_images'])} AI image(s): set \"synthetic_media\" to true (realistic images of "
              "real places, people or events) or to false with a \"synthetic_reason\" saying why none could be mistaken for real.")
        elif not meta.get("synthetic_reason"):
            E('Give "synthetic_reason": one sentence on why the AI images do or do not need YouTube\'s disclosure.')
        if not re.search(r"\bAI\b", description):
            E("The video uses AI images: say so in the description.")

    # release
    privacy, at = meta.get("privacy", "private"), meta.get("publish_at")
    if at:
        try:
            when = datetime.fromisoformat(at)
            if when.tzinfo is None:
                raise ValueError
        except ValueError:
            E(f'"publish_at" must be ISO 8601 with a time zone, e.g. 2026-12-01T18:00:00+07:00 (found {at}).')
        else:
            if privacy != "private":
                E('A scheduled release needs "privacy": "private"; YouTube makes it public at that time.')
            if when <= now:
                E(f'"publish_at" {at} is in the past.')
            elif when.astimezone(ICT).strftime("%Y-%m-%d %H") in taken_slots(project, vd):
                Wn("Another video of the channel is scheduled for the same hour.")
            elif when.astimezone(ICT).hour != SLOT_HOUR[fmt]:
                Wn(f"The channel's slot for a {fmt} video is {SLOT_HOUR[fmt]}:00 Vietnam time; this is {when.astimezone(ICT):%H:%M}.")
    elif meta.get("publish") != "manual" and privacy != "public":
        E('No release time: set "publish_at" (or "next" in publish.json), or "publish": "manual" if the owner will '
          "release it by hand in YouTube Studio.")
    if privacy == "public":
        Wn("privacy is public: the video goes live the moment it uploads, before anyone has listened to it on YouTube.")

    if not meta.get("listen_closely"):
        Wn('"listen_closely" is empty: list the spots where TTS may misread (names, numbers, foreign words).')
    if not meta.get("topic") or not meta.get("model_channel"):
        Wn('"topic" and "model_channel" feed research/log.md; without them the log cannot stop repeats.')
    return {"format": fmt, "duration_s": round(duration, 2), "resolution": [width, height],
            "title": title, "publish_at": at, "privacy": privacy, "ai_images": len(sb["ai_images"])}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video_dir", help="videos/<slug>")
    ap.add_argument("--check-only", action="store_true", help="do not assemble; check what is already in build/")
    ap.add_argument("--slot", action="store_true", help="print the next free release slot for this video and exit")
    ap.add_argument("--format", choices=list(FORMATS), help="with --slot when there is no publish.json yet")
    ap.add_argument("--project", help="channel project folder (default: two levels above the video folder)")
    a = ap.parse_args()
    vd = Path(a.video_dir)
    if not vd.is_dir():
        sys.exit(f"{vd} is not a folder.")
    project = Path(a.project) if a.project else vd.resolve().parent.parent

    if a.slot:
        fmt = a.format or (load_json(vd / "publish.json").get("format") if (vd / "publish.json").exists() else None)
        if fmt not in FORMATS:
            sys.exit("Pass --format short|vertical|long.")
        print(next_slot(fmt, project, vd))
        return

    rep = Report()
    if not a.check_only:
        assemble(vd, project, rep)
    summary = check(vd, project, rep)
    record = vd / "build" / "publish_check.json"
    result = {"passed": not rep.errors, "checked_at": datetime.now(ICT).isoformat(timespec="seconds"),
              **summary, "errors": rep.errors, "warnings": rep.warnings}
    if (vd / "build").is_dir():
        record.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    if rep.errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
