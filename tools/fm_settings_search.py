"""RT2: READ-ONLY search of the FM27 Documents and AppData folders (every file under 5 MB, which includes the preference, config and profile files the
safety tool hashes) for saved layouts: "PlayerReportOverview", "GridComposition", "IsCustom", or "Custom" next to "Composition". Save files (.fm) are
never opened. Nothing is written except the one report json.
    python tools/fm_settings_search.py <out.json>
"""
import json
import re
import sys
from pathlib import Path

HOME = Path.home()
ROOTS = [HOME / "Documents" / "Sports Interactive" / "Football Manager 27", HOME / "AppData" / "Local" / "Sports Interactive" / "Football Manager 27"]
LIMIT = 5 * 1024 * 1024
TERMS = ["PlayerReportOverview", "GridComposition", "IsCustom"]
NEAR = re.compile(r"Custom[^\r\n]{0,60}Composition|Composition[^\r\n]{0,60}Custom")


def texts(data):
    yield "utf-8", data.decode("latin-1")                      # byte-preserving, so offsets match the file
    if b"\x00" in data[:4000]:
        yield "utf-16-le", data.decode("utf-16-le", errors="replace")


def scan(path):
    data = path.read_bytes()
    hits = []
    for enc, text in texts(data):
        pats = [re.compile(re.escape(t)) for t in TERMS] + [NEAR]
        for pat in pats:
            for m in list(pat.finditer(text))[:5]:
                s = text.rfind("\n", 0, m.start()) + 1
                e = text.find("\n", m.end())
                line = text[s:e if e >= 0 else len(text)]
                hits.append({"file": str(path), "size": len(data), "encoding": enc, "match": m.group(0)[:120], "line": line[:200],
                             "context": text[max(0, m.start() - 80):m.end() + 80].replace("\n", " ").replace("\r", " ")})
    return hits


def main(out):
    hits, scanned, skipped = [], 0, {"save_files": 0, "over_5MB": 0, "unreadable": 0}
    errors, samples = {}, {}
    for root in ROOTS:
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            if p.suffix.lower() == ".fm":
                skipped["save_files"] += 1
                continue
            try:
                if p.stat().st_size > LIMIT:
                    skipped["over_5MB"] += 1
                    continue
                hits += scan(p)
                scanned += 1
            except OSError as e:
                skipped["unreadable"] += 1
                key = "%s: %s" % (p.relative_to(root).parts[0] if p.relative_to(root).parts else "", type(e).__name__)
                errors[key] = errors.get(key, 0) + 1
                samples.setdefault(key, "%s | %s" % (str(p)[:160], str(e)[:100]))
    rec = {"roots": [str(r) for r in ROOTS], "files_scanned": scanned, "skipped": skipped, "unreadable_by_folder": errors, "unreadable_samples": samples, "hits": hits}
    Path(out).write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(json.dumps({"files_scanned": scanned, "skipped": skipped, "unreadable_by_folder": errors, "samples": samples, "hits": len(hits)}))
    for h in hits[:40]:
        print(h["file"], h["size"], "|", h["match"], "|", h["line"][:100])


if __name__ == "__main__":
    main(sys.argv[1])
