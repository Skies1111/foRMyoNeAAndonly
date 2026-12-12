# foRMyoNeAAndonly

The gift is a four-page dark slideshow. Pink lilies frame the first three pages; on the last page, five realistic Stargazer lilies gather into a neat, stationary bouquet.

Python/Pillow controls the animation. In about eight seconds, the stems grow from the shared base, closed buds appear, and all five textured lily blooms unfold outward from their centers together. The flowers stay spaced in a fan so they read clearly as a bouquet. A pink bow appears at the end around the gathered stems.

- `assets/lily-sprig.png` — front-facing Stargazer lily
- `assets/lily-sprig-side.png` — side-facing Stargazer lily
- `assets/lily-sprig-angled.png` — angled Stargazer lily
- `assets/lily-opening.webp` — 8-second Python-built assembly animation
- `assets/foRMyoNeAAndonly-assembled.gif` — small preview of the animation

The pink lily PNG artwork also supplies the page-side decorations.

The site uses the bundled Libre Caslon Text font under the SIL Open Font License. Its license is included in `assets/fonts/OFL-Libre-Caslon.txt`.

To rebuild the animation after changing the sprigs:

```sh
python3 -m pip install -r requirements.txt
python3 build_lily_animation.py
```

The flow is welcome → ready question → waiting message or bouquet reveal. Text on the first three pages can be tapped to edit; those edits are saved in that browser.

GitHub Pages deploys the site from `main` at: https://skies1111.github.io/foRMyoNeAAndonly/
