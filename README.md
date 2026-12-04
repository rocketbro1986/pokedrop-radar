# PokéDrop Radar v1
Public, read-only feed for Target, Best Buy and Costco.

## Deploy
1. Create a public GitHub repository named `pokedrop-radar` with main as default branch.
2. Upload all files, including the hidden `.github/workflows` directory (use Git or GitHub Desktop if browser upload omits hidden files).
3. Settings > Pages > Source: GitHub Actions. Enable Actions if needed. Settings > Actions > General: allow workflow read/write permissions if required.
4. Actions > Scan drops > Run workflow. Then run Publish site if it has not already run. Open the Pages deployment URL and share it.

## Limitations
The scanner is a starter, not a proven live service. Source URLs are candidate endpoints and may reject requests or require approved API access. Check scanner health. Use only sources whose terms permit automated access; disable any source that disallows it. No bypass of access controls, no shortened-link expansion, no rendering of JavaScript-only pages. Strict verification requires a recognized retailer product path and a Pokémon page title; it can miss legitimate listings. No live stock/drawing detection yet; verified listings can later expire. New means first observed, not necessarily newly released. Pending links are not shown in the public dashboard, but are in the public JSON. GitHub schedules and deployments can be delayed. Browser refresh is every five minutes and does not itself trigger scans. Public repository schedules can be disabled after inactivity. No alerts or user accounts in v1.

Local preview: `python -m http.server 8000` then open http://localhost:8000. Run `python scan.py` to attempt a scan. Standard library only.
