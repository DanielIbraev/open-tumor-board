# Style guide: "Scan Room"

One look for the README, figures, the Streamlit app and the slides. It's the dark radiology reading room: a dark navy screen, thin grid lines, and two glowing measurement colors.

## Palette

| Role | Hex | Used for |
|---|---|---|
| Background | `#0B1020` | Page and figure background |
| Surface | `#121A2F` | Cards, panels |
| Grid | `#1E2A47` | Grid lines, borders |
| Text | `#E6EDF7` | Body text, titles |
| Muted | `#8B9BB8` | Labels, captions |
| **Cyan** | `#22D3EE` | **FLAIR swelling volume**: always this color |
| **Violet** | `#A78BFA` | **ADC tissue density**: always this color |
| Mint | `#34D399` | A control that passed |
| Amber | `#FBBF24` | A lower-quality scan (1.5 T, thick slices, odd protocol) |
| Coral | `#FB7185` | A control that failed, warnings |

The rule that makes it consistent: **one meaning per color, everywhere.** Cyan is never used for anything but FLAIR volume, violet never for anything but ADC.

## Type

- Headings: `Inter, -apple-system, Segoe UI, sans-serif`, bold.
- Numbers, axis labels, tags: `JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, monospace`.
- SVGs on GitHub can't load web fonts, so always give the full fallback stack.

## Motifs

- **The scan line**: a thin glowing horizontal line that sweeps down. Use it in the banner and the app header only.
- **20 dots**: one per scan date, left to right. Hollow amber ring = lower-quality scan.
- **Cards**: `#121A2F` fill, `1px #1E2A47` border, 12 px corner radius.
- Animations are slow and calm (2 to 4 s), never flashy. This is someone's medical data.

## Hard rules for every visual

1. **Never a real MRI image.** The data terms forbid reposting MRI files, and we treat slices the same way. Illustrations only, labeled as such.
2. Every figure carries the footer: `Research prototype. Not medical advice. · Data: Dan S. / openastrocytoma.com`.
3. Anything with invented numbers is watermarked **MOCKUP**.

## Files

| File | What it is |
|---|---|
| `assets/banner.svg` | Animated hero for the README |
| `assets/how-it-works.svg` | The pipeline in 5 steps, animated connectors |
| `assets/mockup-result.svg` | What the final chart will look like (no real numbers) |

For matplotlib figures, use `otb.style.apply()` once it exists. It will set these colors and fonts.
