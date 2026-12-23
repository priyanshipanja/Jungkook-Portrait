# Jungkook Portrait

Photo-color terminal, PNG, and fullscreen interactive HTML **ASCII portrait** generated with **Python**, **OpenCV**, and **Pillow**.

![Jungkook Photo-Color ASCII Portrait](./output/jungkook_ascii_color.png)

## Features

- **Photo-Color RGB & Monochrome Modes:** Maps true pixel colors from the portrait onto an 18-level monospace ASCII ramp (` .',:;clodxkO0KXNW@`) over a deep black canvas (`#040406`).
- **GrabCut Subject Segmentation:** Separates the subject cleanly from the studio backdrop so hair silhouettes and maroon blazer shoulders stay sharp without noisy background artifacts.
- **Facial Contrast & Edge Enhancement:** Uses LAB-space CLAHE and unsharp masking in `ascii_portrait.py` to preserve eyes, eyebrows, hair strands, lip contours, and ear piercings.
- **Interactive Fullscreen Web & Terminal Modes:** Defaults to **Photo Color** in `output/jungkook_ascii.html` with one-click switching to **Warm Terminal**, **Pure White**, **BTS Purple**, **Replay Typewriter**, **Copy ASCII**, and **Fullscreen**.

## Quickstart

```powershell
pip install -r requirements.txt

# Full RGB photo-color ASCII portrait in terminal + export all outputs
python ascii_portrait.py --color

# Animated line-by-line typing reveal in terminal
python ascii_portrait.py --color --animate

# Use any custom photo and column width
python ascii_portrait.py --image path/to/photo.jpg --cols 160
```

## Project Files

- `ascii_portrait.py` — GrabCut segmentation, contrast tuning, ASCII converter, color/monochrome PNG renderer, and HTML builder.
- `input/jungkook.jpg` — Source portrait photo.
- `output/jungkook_ascii_color.png` — Photo-color monospace PNG export.
- `output/jungkook_ascii.png` — Warm-terminal monochrome PNG export.
- `output/jungkook_ascii.html` — Interactive fullscreen HTML viewer (`Photo Color` default).
- `output/jungkook_ascii.txt` — Raw `104 × 160` plain ASCII grid.
