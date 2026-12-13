#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

// C++17 builds the final-page animation as a self-contained, browser-ready SVG.
// The lily heads, buds, leaves, and natural stem details come from the saved,
// transparent Stargazer lily artwork in ../assets. C++ choreographs the reveal,
// draws the connected bouquet stems, and makes the ribbon.
namespace {
struct Art {
    const char* file;
    int x, y, w, h;
    // Measured on each source sprig, below its last leaf and at the bud.
    int stemX, stemY, budX, budY;
    // Outline around the first complete leaf, excluding neighboring petals.
    const char* leafOutline;
};
struct Flower {
    int art;
    double width, height;
    double headX, headY;
    double sourceHeadX, sourceHeadY;
    bool mirror;
    int bundleOffset, controlX, controlY;
};

const std::array<Art, 3> arts{{
    {"lily-sprig-animation.webp", 70, 87, 853, 1431, 402, 900, 428, 720,
        "M90 720 H444 L467 800 V900 H90Z"},
    {"lily-sprig-side-animation.webp", 29, 14, 953, 1512, 378, 1050, 292, 714,
        "M40 714 H310 L313 747 L330 790 L436 1050 H40Z"},
    {"lily-sprig-angled-animation.webp", 21, 14, 966, 1508, 300, 1120, 166, 856,
        "M120 856 H240 L300 868 L322 852 H420 L463 952 L500 1120 H120Z"},
}};

// Preserve the flower positions. The stalks meet in left-to-right order.
const std::array<Flower, 5> flowers{{
    {0, 221, 370, 104, 310, 594, 461, false, -10,  49, 487},
    {1, 233, 370, 202, 225, 614, 676, false,  -5, 174, 398},
    {2, 250, 370, 318, 220, 532, 922, false,   0, 294, 333},
    {0, 221, 370, 408, 310, 594, 461, true,   10, 463, 487},
    {1, 228, 360, 256, 355, 614, 676, true,    5, 296, 488},
}};

std::string readFile(const std::string& name) {
    std::ifstream in(name, std::ios::binary);
    if (!in) throw std::runtime_error("Cannot read " + name);
    std::ostringstream bytes;
    bytes << in.rdbuf();
    return bytes.str();
}

std::string base64(const std::string& bytes) {
    static constexpr char alphabet[] =
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    std::string out;
    out.reserve((bytes.size() + 2) / 3 * 4);
    std::uint32_t value = 0;
    int bits = -6;
    for (unsigned char c : bytes) {
        value = (value << 8) | c;
        bits += 8;
        while (bits >= 0) {
            out.push_back(alphabet[(value >> bits) & 0x3f]);
            bits -= 6;
        }
    }
    if (bits > -6) out.push_back(alphabet[((value << 8) >> (bits + 8)) & 0x3f]);
    while (out.size() % 4) out.push_back('=');
    return out;
}

// Use the same mapping for the saved art, its cut edge and the growing stalk.
double stageX(const Flower& f, double x) {
    return f.headX + (f.mirror ? -1 : 1) * (x-f.sourceHeadX)*f.width/arts[f.art].w;
}

double stageY(const Flower& f, double y) {
    return f.headY + (y-f.sourceHeadY)*f.height/arts[f.art].h;
}

void emitClip(std::ostream& out, const Flower& f, int i) {
    const Art& a = arts[f.art];
    // Both reveals must stop at the same join. An unrestricted bloom circle
    // would bring the original loose stem back as the petals open.
    out << "<clipPath id=\"sprig" << i << "\"><rect width=\"1024\" height=\"" << a.stemY << "\"/></clipPath>\n";
    out << "<clipPath id=\"leafClip" << i << "\"><path d=\"" << a.leafOutline << "\"/></clipPath>\n";
    out << "<clipPath id=\"headClip" << i << "\"><circle cx=\"" << f.sourceHeadX << "\" cy=\"" << f.sourceHeadY
        << "\" r=\"0\"><animate attributeName=\"r\" from=\"0\" to=\"850\" dur=\"1.9s\" begin=\"3.5s\" fill=\"freeze\"/></circle></clipPath>\n";
}

void emitImageLayer(std::ostream& out, const Flower& f, int i, const char* clip, const char* klass) {
    const Art& a = arts[f.art];
    out << "<svg x=\"" << stageX(f, f.mirror ? a.x+a.w : a.x) << "\" y=\"" << stageY(f, a.y) << "\" width=\"" << f.width << "\" height=\"" << f.height << "\" viewBox=\"" << a.x << " " << a.y << " " << a.w << " " << a.h << "\" preserveAspectRatio=\"none\" overflow=\"visible\"><g";
    if (f.mirror) out << " transform=\"translate(" << (2*a.x+a.w) << " 0) scale(-1 1)\"";
    out << " clip-path=\"url(#sprig" << i << ")\"><use href=\"#art" << f.art << "\" clip-path=\"url(#" << clip << i << ")\"";
    if (std::string(klass) == "bloom") {
        out << " class=\"bloom\" style=\"--delay:3.5s;--cx:" << a.stemX << "px;--cy:" << a.stemY << "px\"";
    } else {
        out << " class=\"leaf\" style=\"--delay:" << 2.65+i*.13 << "s\"";
    }
    out << "/></g></svg>\n";
}

void emitBud(std::ostream& out, const Flower& f, int i) {
    const Art& a = arts[f.art];
    const double x = stageX(f, a.budX);
    const double y = stageY(f, a.budY) - 25;
    out << "<g class=\"bud\" style=\"--delay:" << (3.05+i*.13) << "s\"><path d=\"M" << x << " " << y+28 << " C" << x-16 << " " << y+5 << " " << x-17 << " " << y-35 << " " << x << " " << y-57 << " C" << x+17 << " " << y-35 << " " << x+16 << " " << y+5 << " " << x << " " << y+28 << "Z\" fill=\"url(#budPink)\" stroke=\"#ffd6e4\" stroke-width=\"5\"/><path d=\"M" << x << " " << y+17 << " Q" << x+3 << " " << y-17 << " " << x << " " << y-46 << "\" fill=\"none\" stroke=\"#ffe1e9\" stroke-opacity=\".72\" stroke-width=\"4\"/></g>\n";
}

void emitConnection(std::ostream& out, const Flower& f, int i) {
    const Art& a = arts[f.art];
    const double x = 256 + f.bundleOffset;
    // The stems touch for the full length of the bundle inside the rim.
    // Overlap the sprig by one pixel to avoid a gap at fractional scales.
    out << "<path class=\"connection\" pathLength=\"1\" style=\"--delay:" << i*.13
        << "s\" d=\"M" << x << " 664 V598 C" << x << " 542 " << f.controlX << " " << f.controlY
        << " " << stageX(f, a.stemX) << " " << stageY(f, a.stemY)-1 << "\"/>\n";
}

void emitBow(std::ostream& out) {
    out << R"SVG(<g class="bow" transform="translate(256 630)">
      <path d="M-4 -4 C-25 -39 -60 -48 -73 -29 C-87 -8 -51 9 -7 5 C-43 7 -57 28 -42 39 C-26 49 -11 20 0 5 C11 20 26 49 42 39 C57 28 43 7 7 5 C51 9 87 -8 73 -29 C60 -48 25 -39 4 -4Z" fill="url(#ribbon)" stroke="#ffc1d5" stroke-width="2.5"/>
      <path d="M-4 -2 C-27 -32 -58 -39 -68 -27 C-77 -16 -49 -3 -11 2 M4 -2 C27 -32 58 -39 68 -27 C77 -16 49 -3 11 2" fill="none" stroke="#ffe8ef" stroke-opacity=".76" stroke-width="3"/>
      <path d="M-7 8 C-15 23 -25 40 -31 69 C-15 63 -4 43 0 12 M7 8 C15 23 25 40 31 69 C15 63 4 43 0 12" fill="url(#tail)" stroke="#ffc1d5" stroke-width="2"/>
      <ellipse cx="0" cy="2" rx="12" ry="10" fill="#ffabc7" stroke="#ffe5ed" stroke-width="2"/><path d="M-5 -2 Q0 -7 6 -3" fill="none" stroke="#fff5f7" stroke-width="2"/>
    </g>)SVG";
}

// Enlarge around the bottom point, so the box stays centered in the frame.
constexpr auto boxTransform = "translate(256 758) scale(1.2) translate(-256 -758)";

void emitBoxBack(std::ostream& out) {
    out << "<g class=\"gift-box\" transform=\"" << boxTransform << "\">" << R"SVG(
      <ellipse cx="256" cy="746" rx="83" ry="13" fill="#050408" opacity=".6"/>
      <path d="M184 649 256 624 328 649 314 734 256 758 198 734Z" fill="url(#boxSide)" stroke="#f6a8c6" stroke-width="2"/>
      <path d="M195 656 256 635 317 656 256 678Z" fill="#351522" stroke="#f9b5cf" stroke-width="2"/>
      <path d="M204 656 256 639 308 656 256 674Z" fill="#21101a" stroke="#e780a6" stroke-opacity=".7" stroke-width="1.5"/>
    </g>)SVG";
}

void emitBoxFront(std::ostream& out) {
    out << "<g transform=\"" << boxTransform << "\">" << R"SVG(
      <path d="M184 649 256 674 256 758 198 734Z" fill="url(#boxFrontLeft)" stroke="#ffc8db" stroke-opacity=".8" stroke-width="2"/>
      <path d="M256 674 328 649 314 734 256 758Z" fill="url(#boxFrontRight)" stroke="#ffc8db" stroke-opacity=".8" stroke-width="2"/>
      <path d="M249 672 263 672 263 755 256 758 249 755Z" fill="url(#boxRibbon)"/>
      <path d="M189 699 256 722 320 700 318 714 256 737 192 713Z" fill="url(#boxRibbon)" opacity=".92"/>
      <g class="gift-lid gift-lid-left" transform-origin="191px 651px">
        <path d="M184 649 256 624 256 640 192 663Z" fill="url(#lidPink)" stroke="#ffe1eb" stroke-width="2"/>
        <path d="M191 649 250 629" fill="none" stroke="#fff1f5" stroke-opacity=".78" stroke-width="2"/>
        <path d="M210 657 256 641" fill="none" stroke="#e9ad59" stroke-width="3"/>
      </g>
      <g class="gift-lid gift-lid-right" transform-origin="321px 651px">
        <path d="M256 624 328 649 320 663 256 640Z" fill="url(#lidPink)" stroke="#ffe1eb" stroke-width="2"/>
        <path d="M262 629 321 649" fill="none" stroke="#fff1f5" stroke-opacity=".78" stroke-width="2"/>
        <path d="M256 641 302 657" fill="none" stroke="#e9ad59" stroke-width="3"/>
      </g>
      <g class="box-bow" transform="translate(256 714) scale(.48)">
        <path d="M-4 -2 C-28 -34 -60 -36 -68 -19 C-77 0 -47 12 -8 5 C-40 13 -44 31 -28 35 C-15 39 -5 19 0 6 C5 19 15 39 28 35 C44 31 40 13 8 5 C47 12 77 0 68 -19 C60 -36 28 -34 4 -2Z" fill="url(#ribbon)" stroke="#ffe5ed" stroke-width="3"/>
        <ellipse cx="0" cy="3" rx="11" ry="9" fill="#ffe0e9"/>
      </g>
    </g>)SVG";
}
}

int main(int argc, char** argv) {
    const std::string output = argc > 1 ? argv[1] : "assets/lily-opening.svg";
    try {
        std::array<std::string, arts.size()> encoded;
        for (std::size_t i=0; i<arts.size(); ++i) encoded[i] = base64(readFile(std::string("assets/")+arts[i].file));
        std::ofstream out(output, std::ios::binary);
        if (!out) throw std::runtime_error("Cannot write " + output);

        out << R"SVG(<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 512 768" role="img" aria-labelledby="title description">
<title id="title">A bouquet of pink Stargazer lilies blooms</title>
<desc id="description">Five realistic pink lilies grow from a small open pink gift box, bloom gently, and gather into a bouquet tied with a pink bow.</desc>
<defs>
<linearGradient id="stem" gradientUnits="userSpaceOnUse" x1="0" y1="300" x2="0" y2="640"><stop stop-color="#656f23"/><stop offset=".4" stop-color="#5d732b"/><stop offset="1" stop-color="#304e23"/></linearGradient>
<linearGradient id="budPink" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffe3e8"/><stop offset=".3" stop-color="#f58caf"/><stop offset=".72" stop-color="#cf3975"/><stop offset="1" stop-color="#8c244d"/></linearGradient>
<linearGradient id="ribbon" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffc5d8"/><stop offset=".45" stop-color="#e65f96"/><stop offset="1" stop-color="#9f285b"/></linearGradient>
<linearGradient id="tail" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f48ab0"/><stop offset="1" stop-color="#ad2d62"/></linearGradient>
<linearGradient id="boxSide" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#5c203d"/><stop offset="1" stop-color="#28111f"/></linearGradient>
<linearGradient id="boxFrontLeft" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#9e3f68"/><stop offset="1" stop-color="#64233f"/></linearGradient>
<linearGradient id="boxFrontRight" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#833253"/><stop offset="1" stop-color="#401a30"/></linearGradient>
<linearGradient id="boxRibbon" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffe2a2"/><stop offset=".5" stop-color="#d9a34e"/><stop offset="1" stop-color="#9b6438"/></linearGradient>
<linearGradient id="lidPink" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f7a9c8"/><stop offset=".55" stop-color="#bf527f"/><stop offset="1" stop-color="#7c2b50"/></linearGradient>
<style>
.connection{fill:none;stroke:url(#stem);stroke-width:5.8;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:1;animation:draw-stem 2.9s cubic-bezier(.35,.02,.25,1) var(--delay) forwards}
.leaf{opacity:0;animation:bud-in .45s ease-out var(--delay) forwards}
.bud{opacity:0;animation:bud-in .5s ease-out var(--delay) forwards, bud-out .45s ease-in 4.12s forwards}
.bloom{opacity:0;animation:flower-in 1.8s cubic-bezier(.2,.66,.24,1) var(--delay) forwards;transform-box:view-box;transform-origin:var(--cx) var(--cy)}
.gift-lid{transform-box:view-box;animation-duration:1.05s;animation-timing-function:cubic-bezier(.2,.78,.25,1);animation-delay:.18s;animation-fill-mode:forwards}
.gift-lid-left{animation-name:lid-left-open}.gift-lid-right{animation-name:lid-right-open}
.box-bow{opacity:0;animation:box-bow-in .55s ease-out .75s forwards}
.bow{opacity:0;animation:bow-in 1s ease-out 6.15s forwards}
@keyframes draw-stem{to{stroke-dashoffset:0}}
@keyframes bud-in{to{opacity:1}}
@keyframes bud-out{from{opacity:1}to{opacity:0}}
@keyframes flower-in{0%{opacity:0;transform:scale(.96)}100%{opacity:1;transform:scale(1)}}
@keyframes lid-left-open{to{transform:rotate(-52deg) translate(-5px,-7px)}}
@keyframes lid-right-open{to{transform:rotate(52deg) translate(5px,-7px)}}
@keyframes box-bow-in{to{opacity:1}}
@keyframes bow-in{to{opacity:1}}
</style>
)SVG";
        for (std::size_t i=0; i<arts.size(); ++i)
            out << "<image id=\"art" << i << "\" width=\"1024\" height=\"1536\" href=\"data:image/webp;base64," << encoded[i] << "\"/>\n";
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitClip(out, flowers[i], i);
        out << "</defs>\n";

        emitBoxBack(out);
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitConnection(out, flowers[i], i);
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitImageLayer(out, flowers[i], i, "leafClip", "leaf");
        // Closed buds appear before the photo-real flower heads gently open.
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitBud(out, flowers[i], i);
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitImageLayer(out, flowers[i], i, "headClip", "bloom");

        // Hide the lower ends inside the box, behind the front faces.
        emitBoxFront(out);
        emitBow(out);
        out << "</svg>\n";
        if (!out) throw std::runtime_error("Write failed for " + output);
        std::cout << "Built " << output << " with C++17 (embedded realistic lily art, animated connected stems, buds, blooms, and bow).\n";
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
