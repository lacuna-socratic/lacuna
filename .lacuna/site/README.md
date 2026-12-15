# Lacuna website

React, Vite, TypeScript, Tailwind and Framer Motion. Three pages: Home (`index.html`), Install (`install.html`) and Technicals (`technicals.html`).

```bash
cd .lacuna/site
npm ci
npm run dev      # local preview
npm run build    # static site in dist/
```

CI builds it on every push. Cloudflare Pages builds and hosts it at https://lacunamethod.net: production branch `main`, root directory `.lacuna/site`, build command `npm ci && npm run build`, output directory `dist`, environment variable `NODE_VERSION` = `22`.

## Private stats page

`/admin` is a private dashboard behind Cloudflare Access. Setup and how it works: [ADMIN.md](ADMIN.md).

## Videos

Lacuna's own clips live in `public/videos/` and are copied to `dist/videos/` on build. The site loads nothing from another server; `public/_headers` enforces that with a Content Security Policy.

- `hero.mp4`: hero background
- `mission.mp4`: the large square clip above the scroll-revealed text
- `solution.mp4`: the wide clip in How it works
- `cta.mp4`: the Get Lacuna background; plays once and holds its last frame

The method and copy come from `.lacuna/docs/METHOD.md` and the vault's own docs. Keep the setup sentence in `src/lib/utils.ts` the same as the install guide's.
