"""Build the Golden Gate Night JetBrains theme from Catppuccin Macchiato.

Neutral colours (backgrounds, panels, borders, comments, text) are moved onto the
hue/chroma curve sampled from the dark macOS 27 Golden Gate dynamic wallpaper.
Background tones are darkened via DARKEN; text-range lightness is untouched.
Saturated syntax colours are left alone.

Usage: python3 build.py vendor/Catppuccin.Theme-3.6.2.jar dist/golden-gate-night.jar
Source jar: https://github.com/catppuccin/jetbrains/releases/download/v3.6.2/Catppuccin.Theme-3.6.2.jar
"""
import json
import math
import re
import sys
import zipfile

# (OKLab L, value) samples from the wallpaper: k-means clusters for the dark range,
# rim-line clusters for the light end.
CHROMA = [(.119, .026), (.149, .031), (.196, .037), (.237, .042), (.277, .046), (.321, .052),
          (.361, .057), (.401, .062), (.445, .064), (.499, .066), (.562, .069), (.715, .067)]
HUE = [(.15, 279), (.20, 280), (.24, 281), (.28, 282), (.40, 281), (.445, 278), (.50, 272),
       (.56, 273), (.59, 275), (.715, 282), (.77, 279), (.95, 280)]
# (Macchiato L, new L) for neutrals: darker backgrounds for more contrast against
# text and syntax. Base lands on the wallpaper's #1B1C32 cluster. Identity from 0.49 up.
DARKEN = [(0, 0), (.219, .175), (.250, .205), (.280, .237), (.354, .330), (.426, .415), (.49, .49), (1, 1)]

# Editor-only accent swaps (Catppuccin hex -> pick), chosen from Sanzo Wada's
# "A Dictionary of Color Combinations". Picks outside the neutral window, so the
# remap leaves them as they are.
EDITOR_SWAPS = {
    "cad3f5": "f5ccb9",  # text: Seashell Pink, mixed toward the background to cut glare
    "a6da95": "37b07f",  # strings: Dull Viridian Green #009465, lightened to 6:1
    "f5a97f": "f3a257",  # numbers, constants, decorators: Golden Yellow (#309 with Violet Blue)
}

# Foregrounds set on one attribute after the remap. Catppuccin gives fields the
# text colour, so `{ qty: qty }` and `order.qty` read as one colour without this.
ATTR_COLORS = {
    # object keys, property access, class fields: Vandyke Red #82241F lifted to 5:1
    # (#316 with Dull Viridian Green and Violet)
    "DEFAULT_INSTANCE_FIELD": "d67166",
}

NAME = "Golden Gate Night"
PLUGIN_XML = f"""<idea-plugin>
  <id>io.github.dubkrapht.golden-gate-night</id>
  <name>{NAME}</name>
  <version>1.0.0</version>
  <vendor url="https://github.com/dubkrapht/golden-gate-night">dubkrapht</vendor>
  <description><![CDATA[Indigo theme matched to the dark macOS 27 Golden Gate wallpaper.
  Derived from Catppuccin Macchiato (MIT, Copyright (c) 2022 Catppuccin), see META-INF/LICENSE-catppuccin.]]></description>
  <idea-version since-build="231"/>
  <depends>com.intellij.modules.platform</depends>
  <extensions defaultExtensionNs="com.intellij">
    <themeProvider id="d4f1a688-1aa5-4290-994f-e2eeedd56854" path="/themes/golden-gate-night.theme.json"/>
    <themeProvider id="8f7e7099-049e-41dd-8294-df1bf2f7235a" path="/themes/golden-gate-night-islands.theme.json" targetUi="islands"/>
    <bundledColorScheme id="5d65b10d-a37d-4a48-8c85-e50583b950cd" path="/themes/golden-gate-night"/>
  </extensions>
</idea-plugin>
"""
CATPPUCCIN_LICENSE = """MIT License

Copyright (c) 2022 Catppuccin

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def interp(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return table[-1][1]


def to_lab(rgb):
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (v / 255 for v in rgb))
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (
        0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
        0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
        0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def to_rgb(lab):
    L, a, b = lab
    l, m, s = ((L + 0.3963377774 * a + 0.2158037573 * b) ** 3,
               (L - 0.1055613458 * a - 0.0638541728 * b) ** 3,
               (L - 0.0894841775 * a - 1.2914855480 * b) ** 3)
    lin = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
           -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
           -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
    out = []
    for c in lin:
        c = min(1.0, max(0.0, c))
        out.append(round(255 * (c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)))
    return out


def remap(rgb):
    L, a, b = to_lab(rgb)
    C = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a)) % 360
    # Near-greys have no meaningful hue; treat them as neutrals too.
    hue_w = 1.0 if C < 0.015 else max(0.0, min(1.0, (h - 240) / 15, (330 - h) / 20))
    chroma_w = max(0.0, min(1.0, (0.085 - C) / 0.02))
    w = hue_w * chroma_w
    if w == 0:
        return rgb
    # Text-range neutrals keep their own chroma; the wallpaper has no data that light.
    L2 = L + (interp(DARKEN, L) - L) * w
    t = max(0.0, min(1.0, (L2 - 0.60) / 0.06))
    tc = interp(CHROMA, L2) * (1 - t) + C * t
    th = math.radians(interp(HUE, L2))
    ta, tb = tc * math.cos(th), tc * math.sin(th)
    return to_rgb((L2, a + (ta - a) * w, b + (tb - b) * w))


HEX = re.compile(r'(?<![0-9A-Za-z])(#?)([0-9a-fA-F]{6})([0-9a-fA-F]{2})?(?![0-9A-Za-z])')


def recolor(text):
    def sub(m):
        rgb = [int(m.group(2)[i:i + 2], 16) for i in (0, 2, 4)]
        return m.group(1) + "%02x%02x%02x" % tuple(remap(rgb)) + (m.group(3) or "")
    return HEX.sub(sub, text)


def theme_json(src, name):
    d = json.loads(recolor(src))
    d["name"] = name
    d["author"] = "dubkrapht, derived from Catppuccin Macchiato (MIT)"
    d["editorScheme"] = "/themes/golden-gate-night.xml"
    d["colors"]["accentColor"] = d["colors"]["lavender"]
    return json.dumps(d, indent=2)


def main(src_jar, out_jar):
    with zipfile.ZipFile(src_jar) as z:
        read = lambda p: z.read(p).decode()
        classic = theme_json(read("themes/macchiato.theme.json"), NAME)
        islands = theme_json(read("themes/macchiato-islands.theme.json"), "Islands " + NAME)
        scheme = read("themes/macchiato.xml")
        for old, new in EDITOR_SWAPS.items():
            assert f'value="{old}"' in scheme, f"{old} no longer in upstream scheme"
            scheme = scheme.replace(f'value="{old}"', f'value="{new}"')
        scheme = recolor(scheme).replace(
            '<scheme name="Catppuccin Macchiato"', f'<scheme name="{NAME}"', 1)
        for attr, fg in ATTR_COLORS.items():
            scheme, n = re.subn(rf'(<option name="{attr}">\s*<value>\s*<option name="FOREGROUND" value=")[0-9a-f]{{6}}"',
                                rf'\g<1>{fg}"', scheme)
            assert n == 1, f"{attr} foreground not found in upstream scheme"
    assert f'<scheme name="{NAME}"' in scheme, "scheme header changed upstream"
    with zipfile.ZipFile(out_jar, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\n")
        z.writestr("META-INF/plugin.xml", PLUGIN_XML)
        z.writestr("META-INF/LICENSE-catppuccin", CATPPUCCIN_LICENSE)
        z.writestr("themes/golden-gate-night.theme.json", classic)
        z.writestr("themes/golden-gate-night-islands.theme.json", islands)
        z.writestr("themes/golden-gate-night.xml", scheme)


def self_check():
    dist = lambda x, y: math.dist(to_lab(x), to_lab(y))
    hexrgb = lambda s: [int(s[i:i + 2], 16) for i in (0, 2, 4)]
    base = remap(hexrgb("24273a"))
    assert dist(base, hexrgb("1b1c32")) < 0.01, f"base drifted from wallpaper #1B1C32: {base}"
    accents = ("f4dbd6 f0c6c6 c6a0f6 f5bde6 ee99a0 ed8796 f5a97f eed49f "
               "a6da95 8bd5ca 8aadf4 91d7e3 7dc4e4 b7bdf8").split()
    for accent in accents:
        assert remap(hexrgb(accent)) == hexrgb(accent), f"accent {accent} was changed"
    assert recolor('"#24273a80"').endswith('80"'), "alpha suffix lost"
    for pick in EDITOR_SWAPS.values():
        assert remap(hexrgb(pick)) == hexrgb(pick), f"remap would alter pick {pick}"


if __name__ == "__main__":
    self_check()
    main(*sys.argv[1:3])
