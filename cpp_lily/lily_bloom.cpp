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
struct Art { const char* file; int x, y, w, h; };
struct Flower {
    int art;
    double left, top, width, height;
    double headX, headY;
    double sourceHeadX, sourceHeadY;
    double headCut;
    bool mirror;
};

const std::array<Art, 3> arts{{
    {"lily-sprig-animation.webp", 70, 87, 853, 1431},
    {"lily-sprig-side-animation.webp", 29, 14, 953, 1512},
    {"lily-sprig-angled-animation.webp", 21, 14, 966, 1508},
}};

// Positions make a clear, quiet fan. Every drawn stalk meets the same tie.
const std::array<Flower, 5> flowers{{
    {0, -24, 199, 221, 370, 104, 310, 594, 461, 0.47, false},
    {1, 62,   62, 233, 370, 202, 225, 614, 676, 0.57, false},
    {2, 188,  83, 250, 370, 318, 220, 532, 922, 0.63, false},
    {0, 315, 199, 221, 370, 408, 310, 594, 461, 0.47, true},
    {1, 162, 197, 228, 360, 256, 355, 614, 676, 0.57, true},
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

double flowerLeft(const Flower& f) {
    const Art& a = arts[f.art];
    const double centerX = f.mirror ? 2.0*a.x+a.w-f.sourceHeadX : f.sourceHeadX;
    return f.headX - (centerX-a.x)*f.width/a.w;
}

double flowerTop(const Flower& f) {
    const Art& a = arts[f.art];
    return f.headY - (f.sourceHeadY-a.y)*f.height/a.h;
}

void emitClip(std::ostream& out, const Flower& f, int i) {
    const double cropY = arts[f.art].y;
    const double leafStart = cropY + f.headCut * arts[f.art].h;
    const double stemStart = cropY + 0.70 * arts[f.art].h;
    out << "<clipPath id=\"stemClip" << i << "\" clipPathUnits=\"userSpaceOnUse\"><rect x=\"0\" y=\"" << stemStart << "\" width=\"1024\" height=\"" << 1536.0-stemStart << "\"><animate attributeName=\"y\" from=\"1536\" to=\"" << stemStart << "\" dur=\"2.9s\" begin=\"" << i*.13 << "s\" fill=\"freeze\"/><animate attributeName=\"height\" from=\"0\" to=\"" << 1536.0-stemStart << "\" dur=\"2.9s\" begin=\"" << i*.13 << "s\" fill=\"freeze\"/></rect></clipPath>\n";
    out << "<clipPath id=\"leafClip" << i << "\" clipPathUnits=\"userSpaceOnUse\"><rect x=\"0\" y=\"" << stemStart << "\" width=\"1024\" height=\"0\"><animate attributeName=\"y\" from=\"" << stemStart << "\" to=\"" << leafStart << "\" dur=\"2.2s\" begin=\"2.0s\" fill=\"freeze\"/><animate attributeName=\"height\" from=\"0\" to=\"" << stemStart-leafStart << "\" dur=\"2.2s\" begin=\"2.0s\" fill=\"freeze\"/></rect></clipPath>\n";
    out << "<clipPath id=\"headClip" << i << "\" clipPathUnits=\"userSpaceOnUse\"><circle cx=\"" << f.sourceHeadX << "\" cy=\"" << f.sourceHeadY << "\" r=\"0\"><animate attributeName=\"r\" from=\"0\" to=\"850\" dur=\"1.9s\" begin=\"3.5s\" fill=\"freeze\"/></circle></clipPath>\n";
}

void emitImageLayer(std::ostream& out, const Flower& f, int i, const char* clip, const char* klass) {
    const Art& a = arts[f.art];
    out << "<svg x=\"" << flowerLeft(f) << "\" y=\"" << flowerTop(f) << "\" width=\"" << f.width << "\" height=\"" << f.height << "\" viewBox=\"" << a.x << " " << a.y << " " << a.w << " " << a.h << "\" preserveAspectRatio=\"none\" overflow=\"visible\"><g";
    if (f.mirror) out << " transform=\"translate(" << (2*a.x+a.w) << " 0) scale(-1 1)\"";
    out << "><use href=\"#art" << f.art << "\" clip-path=\"url(#" << clip << i << ")\"";
    if (std::string(klass) == "bloom") {
        out << " class=\"bloom\" style=\"--delay:3.5s;--cx:" << f.sourceHeadX << ";--cy:" << f.sourceHeadY << "\"";
    }
    out << "/></g></svg>\n";
}

void emitBud(std::ostream& out, const Flower& f, int i) {
    const double x = f.headX;
    const double y = f.headY;
    out << "<g class=\"bud\" style=\"--delay:" << (2.75+i*.11) << "s\"><path d=\"M" << x << " " << y+28 << " C" << x-16 << " " << y+5 << " " << x-17 << " " << y-35 << " " << x << " " << y-57 << " C" << x+17 << " " << y-35 << " " << x+16 << " " << y+5 << " " << x << " " << y+28 << "Z\" fill=\"url(#budPink)\" stroke=\"#ffd6e4\" stroke-width=\"5\"/><path d=\"M" << x << " " << y+17 << " Q" << x+3 << " " << y-17 << " " << x << " " << y-46 << "\" fill=\"none\" stroke=\"#ffe1e9\" stroke-opacity=\".72\" stroke-width=\"4\"/></g>\n";
}

void emitConnection(std::ostream& out, const Flower& f, int i) {
    const double rootX = f.headX;
    const double rootY = f.headY + 58;
    const double tieX = 256 + (i-2)*2;
    const double tieY = 652;
    out << "<path class=\"connection\" pathLength=\"1\" style=\"--delay:" << i*.13 << "s\" d=\"M" << tieX << " " << tieY << " C" << tieX+(rootX-tieX)*.12 << " " << tieY-72 << " " << rootX+(tieX-rootX)*.16 << " " << rootY+74 << " " << rootX << " " << rootY << "\"/>\n";
}

void emitBow(std::ostream& out) {
    out << R"SVG(<g class="bow" transform="translate(256 651)">
      <path d="M-4 -4 C-25 -39 -60 -48 -73 -29 C-87 -8 -51 9 -7 5 C-43 7 -57 28 -42 39 C-26 49 -11 20 0 5 C11 20 26 49 42 39 C57 28 43 7 7 5 C51 9 87 -8 73 -29 C60 -48 25 -39 4 -4Z" fill="url(#ribbon)" stroke="#ffc1d5" stroke-width="2.5"/>
      <path d="M-4 -2 C-27 -32 -58 -39 -68 -27 C-77 -16 -49 -3 -11 2 M4 -2 C27 -32 58 -39 68 -27 C77 -16 49 -3 11 2" fill="none" stroke="#ffe8ef" stroke-opacity=".76" stroke-width="3"/>
      <path d="M-7 8 C-15 23 -25 40 -31 69 C-15 63 -4 43 0 12 M7 8 C15 23 25 40 31 69 C15 63 4 43 0 12" fill="url(#tail)" stroke="#ffc1d5" stroke-width="2"/>
      <ellipse cx="0" cy="2" rx="12" ry="10" fill="#ffabc7" stroke="#ffe5ed" stroke-width="2"/><path d="M-5 -2 Q0 -7 6 -3" fill="none" stroke="#fff5f7" stroke-width="2"/>
    </g>)SVG";
}

void emitGiftOpening(std::ostream& out) {
    out << R"SVG(<g class="gift-wrap">
      <g class="gift-left">
        <path d="M256 83 C208 97 121 141 76 214 C95 302 160 375 256 430 C232 343 228 240 256 83Z" fill="url(#giftPaperLeft)" stroke="#ffbad2" stroke-opacity=".88" stroke-width="3"/>
        <path d="M248 103 C203 175 182 278 246 409" fill="none" stroke="#ffe8ef" stroke-opacity=".7" stroke-width="3"/>
        <path d="M228 122 C178 177 132 214 99 226 M211 180 C173 222 147 261 130 287" fill="none" stroke="#ffd9e5" stroke-opacity=".42" stroke-width="2"/>
      </g>
      <g class="gift-right">
        <path d="M256 83 C304 97 391 141 436 214 C417 302 352 375 256 430 C280 343 284 240 256 83Z" fill="url(#giftPaperRight)" stroke="#ffbad2" stroke-opacity=".88" stroke-width="3"/>
        <path d="M264 103 C309 175 330 278 266 409" fill="none" stroke="#ffe8ef" stroke-opacity=".7" stroke-width="3"/>
        <path d="M284 122 C334 177 380 214 413 226 M301 180 C339 222 365 261 382 287" fill="none" stroke="#ffd9e5" stroke-opacity=".42" stroke-width="2"/>
      </g>
      <g class="gift-seal">
        <path d="M246 101 Q256 115 266 101 L266 421 Q256 409 246 421Z" fill="url(#giftRibbon)"/>
        <path d="M89 237 Q256 224 423 237 L418 258 Q256 245 94 258Z" fill="url(#giftRibbon)"/>
        <path d="M250 263 C228 229 205 226 200 244 C196 260 224 270 250 273 C218 279 214 300 229 304 C241 307 250 288 256 275 C262 288 271 307 283 304 C298 300 294 279 262 273 C288 270 316 260 312 244 C307 226 284 229 262 263Z" fill="#f784ae" stroke="#ffe2eb" stroke-width="2.5"/>
        <ellipse cx="256" cy="274" rx="10" ry="9" fill="#ffe6ee" stroke="#fff7f9" stroke-width="2"/>
        <path d="M252 270 Q256 266 260 270" fill="none" stroke="#fff" stroke-width="2"/>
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
<desc id="description">Five realistic pink lilies emerge from connected stems, open gently, and gather into a bouquet tied with a pink bow.</desc>
<defs>
<linearGradient id="stem" x1="0" y1="0" x2="1" y2="0"><stop stop-color="#285b36"/><stop offset=".46" stop-color="#80a861"/><stop offset=".68" stop-color="#3a7846"/><stop offset="1" stop-color="#19462d"/></linearGradient>
<linearGradient id="budPink" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffe3e8"/><stop offset=".3" stop-color="#f58caf"/><stop offset=".72" stop-color="#cf3975"/><stop offset="1" stop-color="#8c244d"/></linearGradient>
<linearGradient id="ribbon" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffc5d8"/><stop offset=".45" stop-color="#e65f96"/><stop offset="1" stop-color="#9f285b"/></linearGradient>
<linearGradient id="tail" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f48ab0"/><stop offset="1" stop-color="#ad2d62"/></linearGradient>
<linearGradient id="giftPaperLeft" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f8abc8"/><stop offset=".44" stop-color="#a84171"/><stop offset="1" stop-color="#431d38"/></linearGradient>
<linearGradient id="giftPaperRight" x1="1" y1="0" x2="0" y2="1"><stop stop-color="#f8abc8"/><stop offset=".44" stop-color="#a84171"/><stop offset="1" stop-color="#431d38"/></linearGradient>
<linearGradient id="giftRibbon" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffe3a4"/><stop offset=".5" stop-color="#eeb85a"/><stop offset="1" stop-color="#9e5c34"/></linearGradient>
<style>
.connection{fill:none;stroke:url(#stem);stroke-width:7;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:1;animation:draw-stem 2.9s cubic-bezier(.35,.02,.25,1) var(--delay) forwards}
.lower-stems path{stroke-dasharray:1;stroke-dashoffset:1;animation:draw-stem 2.6s cubic-bezier(.35,.02,.25,1) .15s forwards}
.bud{opacity:0;animation:bud-in .75s ease-out var(--delay) forwards}
.bloom{opacity:0;animation:flower-in 1.8s cubic-bezier(.2,.66,.24,1) var(--delay) forwards;transform-box:view-box;transform-origin:var(--cx) var(--cy)}
.gift-wrap{opacity:0;animation:gift-in .35s ease-out 2.8s forwards}
.gift-left,.gift-right{transform-box:view-box;transform-origin:256px 275px;animation-duration:1.8s;animation-delay:3.35s;animation-timing-function:cubic-bezier(.2,.72,.2,1);animation-fill-mode:forwards}
.gift-left{animation-name:gift-left-open}.gift-right{animation-name:gift-right-open}
.gift-seal{animation:seal-away .5s ease-in 3.3s forwards}
.bow{opacity:0;animation:bow-in 1s ease-out 6.15s forwards}
@keyframes draw-stem{to{stroke-dashoffset:0}}
@keyframes bud-in{to{opacity:1}}
@keyframes flower-in{0%{opacity:0;transform:scale(.90)}100%{opacity:1;transform:scale(1)}}
@keyframes gift-in{to{opacity:1}}
@keyframes gift-left-open{to{transform:rotate(-58deg) translate(-46px,15px) scale(.84,.9);opacity:0}}
@keyframes gift-right-open{to{transform:rotate(58deg) translate(46px,15px) scale(.84,.9);opacity:0}}
@keyframes seal-away{to{opacity:0;transform:scale(.6)}}
@keyframes bow-in{to{opacity:1}}
</style>
)SVG";
        for (std::size_t i=0; i<arts.size(); ++i)
            out << "<image id=\"art" << i << "\" width=\"1024\" height=\"1536\" href=\"data:image/webp;base64," << encoded[i] << "\"/>\n";
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitClip(out, flowers[i], i);
        out << "</defs>\n";

        // Reveal the leaf-bearing middle of each saved photo sprig.
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitImageLayer(out, flowers[i], i, "leafClip", "leaf");
        // Draw one continuous, same-color stalk from the shared tie to each sprig.
        // These overlay the photo cutouts to keep every stem visibly connected.
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitConnection(out, flowers[i], i);
        // Closed buds appear before the photo-real flower heads gently open.
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitBud(out, flowers[i], i);
        for (int i=0; i<static_cast<int>(flowers.size()); ++i) emitImageLayer(out, flowers[i], i, "headClip", "bloom");
        // A tied paper cover opens in two panels to reveal the lilies like a gift.
        emitGiftOpening(out);

        // Five visibly separate stems continue together below the tied knot.
        out << R"SVG(<g class="lower-stems" fill="none" stroke="url(#stem)" stroke-linecap="round" stroke-width="5" opacity=".96">
<path pathLength="1" d="M237 650 C236 685 232 716 226 754"/><path pathLength="1" d="M246 651 C246 687 244 720 242 760"/><path pathLength="1" d="M255 651 C256 689 256 722 256 762"/><path pathLength="1" d="M264 651 C266 687 268 720 270 760"/><path pathLength="1" d="M273 650 C276 685 280 717 286 754"/>
</g>)SVG";
        emitBow(out);
        out << "</svg>\n";
        if (!out) throw std::runtime_error("Write failed for " + output);
        std::cout << "Built " << output << " with C++17 (embedded realistic lily art, animated connected stems, buds, blooms, and bow).\n";
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
