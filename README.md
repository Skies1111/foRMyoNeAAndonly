# foRMyoNeAAndonly

The gift is a four-slide dark slideshow. Pink lilies frame the first three pages; the last page draws and assembles a bunch of Stargazer lilies with Python.

`build_lily_animation.py` procedurally draws the animation with Pillow: curved stems rise first, leaves unfurl, pink buds form, then six-petal lilies open and gather into a bunch. Petal veins, freckles, highlights, and stamens are code-drawn. The animation does not use flower photos or cutout sprites.

- `assets/lily-opening.webp` — 12-second Python-rendered animation
- `assets/foRMyoNeAAndonly-assembled.gif` — small preview of the animation

The pink lily PNG artwork remains as the side decorations and saved design references; the final-page flowers are generated from code.

To rebuild the animation after changing the sprigs:

```sh
python3 -m pip install -r requirements.txt
python3 build_lily_animation.py
```

The slide text remains editable with **Edit pages**. The flow is welcome → ready question → waiting message or bouquet reveal.

GitHub Pages deploys the site from `main` at: https://skies1111.github.io/foRMyoNeAAndonly/
