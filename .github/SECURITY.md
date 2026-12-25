# Security

Lacuna is a folder of plain files and a few small Python scripts that run on your own computer. It has no server and no accounts. Its only network calls go to GitHub: to download an update when you ask for one, and about once a week to read the latest version's number. The website is static.

## Reporting a problem

Please report security problems privately: on this repo's **Security** tab, choose **Report a vulnerability**. Don't open a public issue.

Useful things to include: what you found, the file or page, and how to reproduce it. We'll reply as soon as we can.

## What counts

- Anything in the engine (`System/`), the skills (`.claude/skills/`) or the hook in `.claude/settings.json` that could run code, delete files outside the vault, or send data anywhere.
- Anything on the website that loads code or media from another server, or could be used to attack visitors.
- Study material, patient details or secrets that slipped into the repo.

## Your own vault

Your notes, misses and settings never leave your computer through Lacuna. If you use an AI tool with your vault, that tool's own privacy terms apply to what you share with it. Never put patient information in your vault.
