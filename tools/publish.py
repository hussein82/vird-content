#!/usr/bin/env python3
"""
Publishes Vird's content for the TV apps.

Reads hisn.json, ayat.json, cities.json and the Mushaf's translations (quran/mushaf/en.txt, tr.txt, meta.json) from
Vird's assets folder (the one source of the content), checks their shape, and writes them with a manifest into v1/:

    v1/manifest.json   {"format": 1, "version": 202612121330, "minApp": 1, "files": {name: {"sha256", "size"}}}
    v1/hisn.json  v1/ayat.json  v1/cities.json
    v1/quran/en.txt  v1/quran/tr.txt  (one line per ayah, as in Vird; en: the text, then a Tab and the footnotes)
    v1/quran/sources.json  (the Mushaf's sources and the QuranEnc versions, for the apps' «About»)

Every field is published as it is in Vird (16 Dec 2026, the owner: no difference between the apps). The one thing left
out is the Android app's licensed mushaf font (the ayat's "q" and "qf"); the build stops if anything else would differ.

The version changes only when a file's content changes, so the TV apps download nothing on other days.
"format" is the folder: a change the old apps cannot read goes to v2/, and v1/ stays as it was for them.

Usage: publish.py ASSETS_DIR OUT_DIR
"""
import datetime
import hashlib
import json
import os
import sys

FORMAT = 1
MIN_APP = 1


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def fail(msg):
    sys.exit("content check failed: " + msg)


def hisn(src):
    chapters = src.get("chapters")
    if not isinstance(chapters, list) or len(chapters) < 100:
        fail("hisn.json: chapters missing or too few")
    for c in chapters:
        if not isinstance(c.get("id"), int) or not c.get("ar") or not isinstance(c.get("items"), list):
            fail("hisn.json: bad chapter %r" % c.get("id"))
        for i in c["items"]:
            if not isinstance(i.get("n"), int) or not i.get("ar"):
                fail("hisn.json: bad item in chapter %d" % c["id"])
    return src


# The mushaf-font fields (q, qf) belong to the Android app's licensed font and are not published.
PRIVATE = ("q", "qf")


def ayat(src):
    def clean(lst, name, least):
        if not isinstance(lst, list) or len(lst) < least:
            fail("ayat.json: %s missing or too few" % name)
        res = []
        for a in lst:
            if not isinstance(a.get("s"), int) or not isinstance(a.get("a"), int) or not a.get("ar"):
                fail("ayat.json: bad ayah in %s" % name)
            res.append({k: v for k, v in a.items() if k not in PRIVATE})
        return res
    surahs = src.get("surahs")
    if not isinstance(surahs, dict) or not surahs:
        fail("ayat.json: surahs missing")
    out = {k: v for k, v in src.items() if k not in ("daily", "friday", "ayat")}
    out.update(daily=clean(src.get("daily"), "daily", 300), friday=clean(src.get("friday", []), "friday", 0),
               ayat=clean(src.get("ayat", []), "ayat", 0))
    return out


AYAT = 6236


def quran(mushaf):
    """The Mushaf's two translations, byte for byte as in Vird, and its sources."""
    out = {}
    for lang in ("en", "tr"):
        with open(os.path.join(mushaf, lang + ".txt"), "rb") as f:
            data = f.read()
        lines = data.decode("utf-8").split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        if len(lines) != AYAT or any(not l.strip() for l in lines):
            fail("quran/%s.txt: %d lines, want %d, none empty" % (lang, len(lines), AYAT))
        out["quran/%s.txt" % lang] = data
    meta = load(os.path.join(mushaf, "meta.json"))
    if not meta.get("sources"):
        fail("quran/meta.json: sources missing")
    out["quran/sources.json"] = dump(meta["sources"])
    return out


def cities(src):
    if not isinstance(src, list) or len(src) < 500:
        fail("cities.json: missing or too few")
    for c in src:
        if not all(k in c for k in ("ar", "tr", "cc", "lat", "lng", "tz")):
            fail("cities.json: bad city %r" % c)
    # Order is kept as it is: the apps save the chosen city by its place in this list.
    return src


def same(assets, files):
    """Stops if a published file differs from Vird's in anything but the private fields."""
    def strip(o):
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items() if k not in PRIVATE}
        if isinstance(o, list):
            return [strip(v) for v in o]
        return o
    for name in ("hisn.json", "ayat.json", "cities.json"):
        if json.loads(files[name].decode("utf-8")) != strip(load(os.path.join(assets, name))):
            fail(name + " differs from Vird's")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    assets, out_root = sys.argv[1], sys.argv[2]
    out = os.path.join(out_root, "v%d" % FORMAT)
    os.makedirs(out, exist_ok=True)

    files = {
        "hisn.json": dump(hisn(load(os.path.join(assets, "hisn.json")))),
        "ayat.json": dump(ayat(load(os.path.join(assets, "ayat.json")))),
        "cities.json": dump(cities(load(os.path.join(assets, "cities.json")))),
    }
    files.update(quran(os.path.join(assets, "quran", "mushaf")))
    same(assets, files)
    entries = {name: {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)} for name, data in files.items()}

    manifest_path = os.path.join(out, "manifest.json")
    old = load(manifest_path) if os.path.exists(manifest_path) else None
    if old and old.get("files") == entries and old.get("minApp") == MIN_APP:
        print("content unchanged (version %s)" % old["version"])
        return

    for name, data in files.items():
        os.makedirs(os.path.dirname(os.path.join(out, name)), exist_ok=True)
        with open(os.path.join(out, name), "wb") as f:
            f.write(data)
    version = int(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M"))
    if old and version <= old.get("version", 0):
        version = old["version"] + 1
    manifest = {"format": FORMAT, "version": version, "minApp": MIN_APP, "files": entries}
    with open(manifest_path, "wb") as f:
        f.write(json.dumps(manifest, indent=1).encode("utf-8") + b"\n")
    print("published version %d" % version)
    for name, e in entries.items():
        print("  %s  %7d bytes  %s" % (name, e["size"], e["sha256"][:12]))


if __name__ == "__main__":
    main()
