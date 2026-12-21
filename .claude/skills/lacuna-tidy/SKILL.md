---
name: lacuna-tidy
description: "Settle a Lacuna vault's housekeeping list (System/tidy-report.md): exact copies, notes with the same name, leftover download names, one topic under two codes. Use for \"tidy\" or \"clean up the vault\". Never during a practice exam or a tutoring session."
---

# Tidy

Run `python3 System/tidy.py check`, then settle each item. Don't read whole notes: compare with the script below. Move with `git mv` if the vault uses git, otherwise a plain move, so it can be undone. **Never delete or edit a note.**

## Exact copies
Keep the one that's filed best (in its subject's folder, with the plainer name). Move the others to `Archive/`, making the folder if needed.

## Maybe one topic under two codes
Ask the student whether they're the same topic. If so, change the newer code to the older one in the `concept` column of `System/misses.csv` (with Python's `csv` module), and in `NEW`, `CORRECT` and other result lines in `Sessions/`. If not, add the line to `System/tidy-keep.txt` as below.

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
