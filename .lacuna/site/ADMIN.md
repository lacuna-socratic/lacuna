# Private stats page

`https://lacunamethod.net/admin` shows site visitors, GitHub repo views, ZIP downloads and stars on one page. Only people you allow in Cloudflare Access can open it.

- `public/admin/` is the page. It holds no data and no secrets.
- `functions/admin/api/stats.js` is a Cloudflare Pages Function. It checks the Access sign-in, then reads Cloudflare Web Analytics, GitHub, and the daily history in the private `lacuna-socratic/lacuna-stats` repo. The tokens live in Cloudflare, never in this repo or the browser.

## One-time setup

1. **Lock the page with Cloudflare Access.** Cloudflare dashboard > Zero Trust (the free plan is enough; pick a team name when asked). Access > Applications > Add an application > Self-hosted.
   - Public hostnames: `lacunamethod.net` path `admin`, and `www.lacunamethod.net` path `admin`.
   - Policy: Action Allow, Include > Emails > your email. Login method: One-time PIN.
   - After saving, copy the application's **Application Audience (AUD) tag**, and note your team domain (Settings > Custom Pages, it looks like `yourteam.cloudflareaccess.com`).
2. **GitHub token.** github.com > Settings > Developer settings > Fine-grained tokens > Generate. Resource owner `lacuna-socratic`, repositories `lacuna` and `lacuna-stats`, permissions Administration: Read-only and Contents: Read-only.
3. **Cloudflare analytics token.** My Profile > API Tokens > Create Token > Custom: Account > Account Analytics > Read, for your account. Your account ID is on the dashboard home page (right column, or in the URL). The Web Analytics site tag: Analytics & Logs > Web Analytics > lacunamethod.net; it is the `siteTag` value in the page's URL.
4. **Add them to the Pages project.** Workers & Pages > lacuna > Settings > Variables and Secrets, Production:

   | Name | Value | Type |
   |---|---|---|
   | `ACCESS_TEAM_DOMAIN` | `yourteam.cloudflareaccess.com` | Text |
   | `ACCESS_AUD` | the AUD tag | Text |
   | `GITHUB_TOKEN` | the GitHub token | Secret |
   | `CF_API_TOKEN` | the Cloudflare token | Secret |
   | `CF_ACCOUNT_ID` | account ID | Text |
   | `CF_WA_SITE_TAG` | site tag | Text |

   Then redeploy (Deployments > latest > Retry deployment) so the function sees them.

The data endpoint refuses any request without a valid Access sign-in for this application, so the `pages.dev` address and preview deployments expose nothing even though Access only guards the custom domain. The page shell itself is harmless if seen.

The GitHub token expires on the date you chose; when the page shows a GitHub error, make a new one and replace `GITHUB_TOKEN`.
