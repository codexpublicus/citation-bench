# Site assets

What `bench/render.py` copies beside the pages: the stylesheet, the fonts
([README](fonts/README.md)), the icons, and the headers a static host should send.
The site is an assets-only Cloudflare Worker ([wrangler.jsonc](../wrangler.jsonc)),
deployed by [deploy-site.yml](../.github/workflows/deploy-site.yml).

`footer.html` and `footer.css` are the footer the Codex Publicus sites share. `style.css`
has everything else, including the engines' eight colors, which
[bench/charts.py](../bench/charts.py) gives out by name.
