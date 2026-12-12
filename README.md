# foRMyoNeAAndonly

The gift is a four-slide dark slideshow. Pink lilies frame the first three pages; the last page assembles realistic Stargazer lilies into a bunch.

Python/Pillow controls the animation. The realistic lily sprigs rise from their stems, reveal their leaves and blooms, then gather into one bunch. The three transparent sprig images share the same Stargazer reference and are animated together rather than crossfading between two bouquet photos.

- `assets/lily-sprig.png` — front-facing Stargazer lily
- `assets/lily-sprig-side.png` — side-facing Stargazer lily
- `assets/lily-sprig-angled.png` — angled Stargazer lily
- `assets/lily-opening.webp` — 12-second Python-built assembly animation
- `assets/foRMyoNeAAndonly-assembled.gif` — small preview of the animation

The pink lily PNG artwork also supplies the page-side decorations.

To rebuild the animation after changing the sprigs:

```sh
python3 -m pip install -r requirements.txt
python3 build_lily_animation.py
```

The slide text remains editable with **Edit pages**. The flow is welcome → ready question → waiting message or bouquet reveal.

GitHub Pages deploys the site from `main` at: https://skies1111.github.io/foRMyoNeAAndonly/
