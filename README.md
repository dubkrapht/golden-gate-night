# Golden Gate Night

A dark JetBrains IDE theme in the indigo of the dark macOS 27 Golden Gate dynamic wallpaper. The editor accents come from Sanzo Wada's *A Dictionary of Color Combinations*.

I wanted WebStorm to match my desktop, so I built this on top of [Catppuccin Macchiato](https://github.com/catppuccin/jetbrains). A script moves Catppuccin's neutral colors (backgrounds, panels, borders, comments) onto colors sampled from the wallpaper and swaps four editor accents for Wada colors. Everything else stays Catppuccin.

## Install

1. Download `golden-gate-night.jar` from the [latest release](https://github.com/dubkrapht/golden-gate-night/releases/latest).
2. Install it from disk in Settings → Plugins. Or copy the jar into your IDE's `plugins` folder and restart the IDE. On macOS that folder is `~/Library/Application Support/JetBrains/<Product><Version>/plugins`.
3. In Settings → Appearance & Behavior → Appearance, pick **Golden Gate Night** for the classic UI or **Islands Golden Gate Night** for the Islands UI. The editor color scheme of the same name comes with it.

It needs a 2023.1 or newer JetBrains IDE. I've tested it on WebStorm 2026.3.1.

## Colors

| Role | Color | Source |
| --- | --- | --- |
| Editor background | `#1B1C32` | Wallpaper |
| Panels | `#141528` | Wallpaper ramp |
| Toolbars | `#0D0E1F` | Wallpaper ramp |
| Text | `#F5CCB9` | Wada's Seashell Pink, mixed slightly toward the background |
| Object keys, fields | `#D67166` | Wada's Vandyke Red `#82241F`, lightened to 5:1 |
| Strings | `#37B07F` | Wada's Dull Viridian Green `#009465`, lightened to 6:1 |
| Numbers, constants | `#F3A257` | Wada's Golden Yellow |
| Types | `#EED49F` | Catppuccin yellow, nearly identical to Wada's Ivory Buff |
| Keywords | `#C6A0F6` | Catppuccin mauve |

Contrast against the editor background is 11.3:1 for text, 5.1:1 for object keys, 6.1:1 for strings, 8.0:1 for numbers and 6.0:1 for comments.

I sampled 24 frames of the dark wallpaper videos and clustered the pixels in OKLab. Every colored pixel falls between hue 264° and 293°, so the wallpaper is really one indigo at different depths. Neutrals keep Catppuccin's lightness steps, which keeps its contrast tuning. The background range is the exception. It's darker than Catppuccin's, for more contrast.

## Build

Python 3, standard library only:

```sh
python3 build.py vendor/Catppuccin.Theme-3.6.2.jar dist/golden-gate-night.jar
```

The settings sit at the top of `build.py`:

- `CHROMA` and `HUE` hold the wallpaper's color curves by lightness.
- `DARKEN` sets how dark the background tones get.
- `EDITOR_SWAPS` holds the Wada accents.
- `ATTR_COLORS` gives single attributes their own color, such as object keys.

The build fails if a change would shift one of Catppuccin's accent colors or move the background away from the wallpaper.

## Credits

- [Catppuccin for JetBrains](https://github.com/catppuccin/jetbrains) (MIT). `vendor/` holds the unmodified v3.6.2 release jar.
- The Wada hex values come from Matt DesLauriers' [dictionary-of-colour-combinations](https://github.com/mattdesl/dictionary-of-colour-combinations) dataset (MIT).
- I sampled the background colors from Apple's macOS 27 Golden Gate wallpaper. The repo contains no wallpaper images. Not affiliated with Apple, JetBrains or Catppuccin.

## License

MIT. See `LICENSE`, which also carries Catppuccin's notice.
