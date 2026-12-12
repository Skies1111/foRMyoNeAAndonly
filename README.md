# foRMyoNeAAndonly

A four-page dark slideshow gift with pink Stargazer lilies framing the first three pages. The last page reveals a realistic lily bouquet: connected stems grow from one shared base, leaves and buds appear next, the pink blooms open calmly, and a bow finishes the bouquet.

The final-page animation is generated in C++17 and embeds the saved transparent lily artwork. Rebuild it from the project root with:

```sh
c++ -std=c++17 -O2 cpp_lily/lily_bloom.cpp -o /tmp/lily_bloom
/tmp/lily_bloom assets/lily-opening.svg
```

The saved lily source artwork is in `assets/lily-sprig.png`, `assets/lily-sprig-side.png`, and `assets/lily-sprig-angled.png`. Compressed WebP copies keep the animated page lightweight. The page-side decorations use `assets/pink-lily-stem.png`.

The design uses the bundled Libre Caslon Text font under the SIL Open Font License; its license is in `assets/fonts/OFL-Libre-Caslon.txt`. Text on the first three pages can be tapped to edit, with edits saved in that browser.

The flow is welcome → ready question → waiting message or bouquet reveal. The C++ lily animation is used only on the last page.

GitHub Pages deploys from `main` at https://skies1111.github.io/foRMyoNeAAndonly/
