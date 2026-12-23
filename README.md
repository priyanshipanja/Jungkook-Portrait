# ASCII Portrait Generator

Convert portrait photography into high-detail terminal, PNG, and fullscreen interactive HTML **ASCII code portraits** using **Python**, **OpenCV**, and **Pillow**.

![ASCII Portrait Preview](./output/jungkook_ascii.png)

## Features

- **GrabCut Subject Segmentation:** Separates the subject cleanly from the studio backdrop so hair silhouettes and blazer shoulders remain sharp on a pure black background without noisy background artifacts.
- **Facial Contrast & Edge Enhancement:** Uses LAB-space CLAHE and unsharp masking in `ascii_portrait.py` to keep eyes, eyebrows, hair strands, and facial contours sharp across an 18-character density ramp.
- **Multi-Format Exports:** Generates plain ASCII text (`output/jungkook_ascii.txt`), a high-res monospace PNG (`output/jungkook_ascii.png`), and a standalone interactive HTML viewer (`output/jungkook_ascii.html`).
- **Interactive Web & Terminal Modes:** Supports Warm Terminal, Pure White, Purple, and Photo True-Color modes, plus a line-by-line typewriter reveal animation (`--animate`) and ANSI RGB terminal rendering (`--color`).

## Quickstart

```powershell
pip install -r requirements.txt

# Print warm-cream ASCII portrait in terminal and export TXT / PNG / HTML
python ascii_portrait.py

# Animated line-by-line typing reveal in terminal
python ascii_portrait.py --animate

# Full RGB ANSI color terminal portrait
python ascii_portrait.py --color --animate

# Use any custom photo and column width
python ascii_portrait.py --image path/to/photo.jpg --cols 160
```

## Project Files

- `ascii_portrait.py` — Image segmentation, contrast tuning, ASCII converter, PNG renderer, and HTML builder.
- `input/jungkook.jpg` — Source portrait image.
- `output/jungkook_ascii.html` — Standalone interactive fullscreen viewer (`Warm Terminal`, `Pure White`, `BTS Purple`, `Photo Color`, `Replay Typewriter`, `Copy ASCII`, `Fullscreen`).
- `output/jungkook_ascii.png` — Monospace dark-canvas PNG export.
- `output/jungkook_ascii.txt` — Raw `104 × 160` plain ASCII grid.
