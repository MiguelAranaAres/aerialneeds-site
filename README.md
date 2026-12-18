# aerialneeds.com — static storefront

Fast, pre-rendered site for Aerial Needs. Product data, prices and stock come from Shopify
(Storefront API); the cart and checkout stay on Shopify, so payments, DSers and Collective keep working.

- `build.mjs` — generates every product, collection and page into `dist/` (same URLs as the old Shopify theme)
- `assets/cart.js` — cart drawer → Shopify checkout, US/CO/VE pricing, search
- `assets/shopify-analytics.js` — Shopify Analytics (sessions, live view, product/collection views, searches,
  add-to-cart) through Shopify's own consent and analytics scripts; nothing is sent until Shopify's consent check
  allows it. Turn off with `"shopifyAnalytics": false` in `config.json`. Not loaded on preview builds.
- `config.json` — shop domain, public Storefront token, menu, home title
- `.github/workflows/deploy.yml` — rebuilds on every push and every 4 hours; "Run workflow" for an instant refresh

Changing a product in Shopify? It shows up on the site at the next rebuild (≤4 h) or click **Actions → Build & deploy → Run workflow**.

## Brand tools (`tools/`)
- `tools/logo.py FONT FONT OUTDIR` — rebuilds the SVG logo family (stacked, horizontal, AN submark, favicon) from Jost:
  `python3 tools/logo.py assets/fonts/jost-var.woff2 assets/fonts/jost-var.woff2 assets/brand`
- `tools/photo.py IN OUT [fill]` — product photo standard: cut out product, charcoal studio background,
  centered at ~80% fill, 2048×2048. Needs `pip install "rembg[cpu]" opencv-python pillow`.
  White-background shots use an edge flood-fill (keeps white trim); other shots use rembg. Review every output.
