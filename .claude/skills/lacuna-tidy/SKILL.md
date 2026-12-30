---
name: lacuna-tidy
description: "Settle a Lacuna vault's housekeeping list (System/tidy-report.md): exact copies, notes with the same name, leftover download names, one topic under two codes. Use for \"tidy\" or \"clean up the vault\". Never during a practice exam or a tutoring session."
---

# Tidy

Run `python3 System/tidy.py check`, then settle each item. Don't read whole notes: compare with the script below. Move with `git mv` if the vault uses git, otherwise a plain move, so it can be undone. If `System/review-queue.md` lists a note you move or rename, change its path there too. **Never delete or edit a note.**

## Exact copies
Keep the one that's filed best (in its subject's folder, with the plainer name). Move the others to `Archive/`, making the folder if needed.

## Maybe one topic under two codes
Ask the student whether they're the same topic. Then save their answer, with the newer code first: `same_as` is the older code. If they're different, send `"same_as": null, "different_from": "mi-workup"` instead, and the pair isn't raised again.

```
python3 System/record.py <<'JSON'
{"action": "topic", "new": "workup-mi", "same_as": "mi-workup"}
JSON
```

Their history joins under the older name. Nothing in `misses.csv` or `Sessions/` is rewritten, and `"same_as": null` later undoes it. Never edit the codes by hand.

## New topics not compared yet
If the Dashboard says new topics haven't been compared with the older ones, run `python3 System/record.py` with `{"action": "topics"}`. For each, compare what it tests with the ones listed and save your choice the same way. You can decide these yourself; ask the student only when it's a close call.

## Same name, maybe the same material
Check how much of the smaller note is in the bigger one:

```bash
python3 - "Sources/A.md" "Sources/B.md" <<'E'
import sys; a,b=(set(l.strip() for l in open(p, encoding="utf8") if len(l.strip())>20) for p in sys.argv[1:])
s,l=sorted((a,b),key=len); print(f"{len(s&l)/max(1,len(s)):.0%} of the smaller note is in the bigger one")
E
```

- **90% or more:** the smaller is an older copy. Move it to `Archive/` (same subfolder). Search stops returning it twice.
- **Less:** they're different notes. Copy the report line, without the leading "- ", into `System/tidy-keep.txt` so it isn't raised again.

## Leftover download name
Like `Cardiology outline (3)`. Rename it to a plain name, unless that name is taken.

## Finish
Run `python3 System/tidy.py`, then `python3 System/lacuna.py`. Neither should print PROBLEM. Tell the student in one or two lines what moved or was renamed. Ask first only for something these rules don't cover.
