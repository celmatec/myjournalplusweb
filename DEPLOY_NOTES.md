# MyJournal+ — Deploy notes (2026-12-17 upgrade)

## What this package includes
- Multi-platform Updates & Downloads page (Web, Android, Windows, PWA)
- Homepage + About messaging (free for life, multi-platform)
- Privacy & Terms accuracy pass
- Shared footer on public pages (no “Developed by Kelvin” line in footers)
- Premium gate popup redesign
- Payment page: **PayChangu or PayPal** by location/preference
- Referral marketing (10 genuine retaining users → 1 month Premium)
- `llms.txt` / `llms-full.txt`
- `robots.txt` + `sitemap.xml`
- `scripts/validate_seo.py`

## Before go-live
1. Edit `js/release-config.js` and replace:
   - `[ANDROID_GITHUB_RELEASE_URL]`
   - `[WINDOWS_GITHUB_RELEASE_URL]`
   - version / date / size placeholders
2. Confirm PayChangu **and** PayPal backend env vars are set (both payment paths remain in `payment.html`).
3. Run: `python3 scripts/validate_seo.py`
4. Deploy static files to your existing host (GitHub Pages / current pipeline).
5. Re-submit `https://myjournalplus.com/sitemap.xml` in Search Console if needed.

## Support
support@myjournalplus.com
