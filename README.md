# foRMyoNeAAndonly

The gift is a four-slide dark slideshow. Pink lilies frame the first three pages; the last page assembles realistic Stargazer lily sprigs into a bunch.

The Python animation uses three consistent transparent lily sprigs:

- `assets/lily-sprig.png` — front-facing Stargazer lily
- `assets/lily-sprig-side.png` — side-facing Stargazer lily
- `assets/lily-sprig-angled.png` — angled Stargazer lily
- `assets/lily-opening.webp` — 12-second Python-built animation: stems rise separately, leaves appear, the lilies bloom, and the stems gather together

The original floral art remains in `assets/pink-lily-stem.png`, `assets/pink-lily-buds.png`, and `assets/pink-lily-bouquet.png` for the side decorations and saved design references.

To rebuild the animation after changing the sprigs:

```sh
python3 -m pip install -r requirements.txt
python3 build_lily_animation.py
```

The slide text remains editable with **Edit pages**. The flow is welcome → ready question → waiting message or bouquet reveal.

GitHub Pages deploys the site from `main` at: https://skies1111.github.io/foRMyoNeAAndonly/
