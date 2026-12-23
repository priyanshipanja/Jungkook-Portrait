"""Convert a portrait photo into a high-detail terminal, PNG, and HTML ASCII portrait."""

import argparse
import html as html_lib
import json
import os
import sys
import time
from typing import Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Rich 18-level ramp with clean visual progression from dark to bright highlights
ASCII_RAMP = " .',:;clodxkO0KXNW@"

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_IMAGE = os.path.join(ROOT_DIR, "input", "jungkook.jpg")
OUT_DIR = os.path.join(ROOT_DIR, "output")


def compute_portrait_mask(bgr: np.ndarray) -> np.ndarray:
    """Segment the portrait subject cleanly while keeping full shoulders & blazer edge-to-edge."""
    h, w = bgr.shape[:2]
    mask = np.full((h, w), cv2.GC_PR_FGD, dtype=np.uint8)

    # Top corners & upper left/right backdrop margins are background
    mask[: int(h * 0.14), : int(w * 0.18)] = cv2.GC_BGD
    mask[: int(h * 0.14), int(w * 0.82) :] = cv2.GC_BGD
    mask[: int(h * 0.56), : int(w * 0.06)] = cv2.GC_PR_BGD
    mask[: int(h * 0.56), int(w * 0.94) :] = cv2.GC_PR_BGD

    # Definite foreground: central face region + lower blazer shoulders spanning full width
    mask[int(h * 0.18) : int(h * 0.60), int(w * 0.28) : int(w * 0.72)] = cv2.GC_FGD
    mask[int(h * 0.74) :, int(w * 0.08) : int(w * 0.92)] = cv2.GC_FGD

    bg_model = np.zeros((1, 65), np.float64)
    fg_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(bgr, mask, None, bg_model, fg_model, 5, cv2.GC_INIT_WITH_MASK)

    fg_mask = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1.0, 0.0).astype(np.float32)
    fg_mask = cv2.GaussianBlur(fg_mask, (7, 7), 0)
    return fg_mask


def enhance_portrait_for_ascii(
    bgr: np.ndarray, cols: int, aspect_scale: float = 0.46
) -> Tuple[np.ndarray, np.ndarray]:
    """Resize with monospace aspect correction, segment subject, and sharpen facial contrast."""
    h, w = bgr.shape[:2]
    rows = max(24, int(round((h / w) * cols * aspect_scale)))

    fg_mask_full = compute_portrait_mask(bgr)
    fg_small = cv2.resize(fg_mask_full, (cols, rows), interpolation=cv2.INTER_AREA)

    # Subtle local contrast on luminance for crisp irises, bangs, nose, and lip line
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    l_clahe = clahe.apply(l_ch)
    bgr_enh = cv2.cvtColor(cv2.merge([l_clahe, a_ch, b_ch]), cv2.COLOR_LAB2BGR)

    # Unsharp sharpening
    blurred = cv2.GaussianBlur(bgr_enh, (0, 0), 1.4)
    bgr_sharp = cv2.addWeighted(bgr_enh, 1.38, blurred, -0.38, 0)

    resized_bgr = cv2.resize(bgr, (cols, rows), interpolation=cv2.INTER_AREA)
    gray_raw = cv2.cvtColor(resized_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gray_enh = cv2.cvtColor(
        cv2.resize(bgr_sharp, (cols, rows), interpolation=cv2.INTER_AREA),
        cv2.COLOR_BGR2GRAY,
    ).astype(np.float32)

    gray = 0.65 * gray_raw + 0.35 * gray_enh

    # Preserve deep darks in pupils/brows/mouth/hair while stretching bright skin smoothly
    norm = np.clip((gray - 6.0) / 205.0, 0.0, 1.0)
    norm = np.power(norm, 1.18)

    # Keep outer hair/blazer contour gently visible inside foreground without studio wall halo
    fg_bin = (fg_small > 0.45).astype(np.uint8)
    fg_bin = cv2.erode(fg_bin, np.ones((3, 3), np.uint8), iterations=1).astype(bool)
    suit_or_hair_silhouette = fg_bin & (gray_raw < 30.0)
    norm = np.where(fg_bin, norm, 0.0)
    # Give dark hair/suit very faint texture (`.` / `,`) only if not face center (eyes/brows stay ultra dark)
    yy, xx = np.mgrid[0:rows, 0:cols]
    face_box = (yy > rows * 0.22) & (yy < rows * 0.58) & (xx > cols * 0.28) & (xx < cols * 0.72)
    silhouette_floor = np.where(suit_or_hair_silhouette & (~face_box), 0.10, 0.0)
    norm = np.maximum(norm, silhouette_floor)

    # Crisp edge highlight for hair strands, ear hoops, collar, and lapel
    edges = np.abs(cv2.Laplacian(gray_raw, cv2.CV_32F, ksize=3))
    edge_boost = np.clip((edges - 14.0) / 90.0, 0.0, 0.24) * fg_bin
    norm = np.clip(norm + edge_boost, 0.0, 1.0)

    return norm, resized_bgr


def to_ascii_grid(norm: np.ndarray, ramp: str = ASCII_RAMP) -> list[str]:
    max_idx = len(ramp) - 1
    lines = []
    for row in norm:
        chars = [ramp[int(round(val * max_idx))] for val in row]
        lines.append("".join(chars))
    return lines


def render_ascii_png(
    lines: list[str],
    out_path: str,
    bgr_small: np.ndarray = None,
    text_rgb: Tuple[int, int, int] = (239, 232, 214),
    bg_rgb: Tuple[int, int, int] = (4, 4, 6),
) -> None:
    """Render ASCII lines onto a sharp black canvas PNG (monochrome or photo RGB color)."""
    font_size = 13
    font = None
    for candidate in (
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\lucon.ttf",
        r"C:\Windows\Fonts\cour.ttf",
    ):
        if os.path.isfile(candidate):
            font = ImageFont.truetype(candidate, font_size)
            break
    if font is None:
        font = ImageFont.load_default()

    char_w = int(round(font.getlength("M")))
    line_h = int(round(font_size * 1.05))
    pad = 20

    cols = max(len(line) for line in lines) if lines else 1
    rows = len(lines)
    img_w = cols * char_w + pad * 2
    img_h = rows * line_h + pad * 2

    canvas = Image.new("RGB", (img_w, img_h), bg_rgb)
    draw = ImageDraw.Draw(canvas)
    for r_idx, line in enumerate(lines):
        y = pad + r_idx * line_h
        if bgr_small is None:
            draw.text((pad, y), line, font=font, fill=text_rgb)
        else:
            for c_idx, ch in enumerate(line):
                if ch == " ":
                    continue
                b, g, r = [int(x) for x in bgr_small[r_idx, c_idx]]
                # Lift dark maroon jacket/hair tones cleanly against pure black background
                r = min(255, int(r * 1.30 + 28))
                g = min(255, int(g * 1.24 + 24))
                b = min(255, int(b * 1.24 + 24))
                draw.text((pad + c_idx * char_w, y), ch, font=font, fill=(r, g, b))

    canvas.save(out_path)


def json_dumps_safe(s: str) -> str:
    return json.dumps(s).replace("</", "<\\/")


def write_html_viewer(
    lines: list[str],
    bgr_small: np.ndarray,
    out_path: str,
    title: str = "Jungkook — ASCII Code Portrait",
) -> None:
    """Create a standalone interactive fullscreen HTML viewer modeled on black-screen ASCII art."""
    plain_text = "\n".join(lines)

    color_rows = []
    for r_idx, line in enumerate(lines):
        spans = []
        for c_idx, ch in enumerate(line):
            if ch == " ":
                spans.append(" ")
            else:
                b, g, r = [int(x) for x in bgr_small[r_idx, c_idx]]
                r = min(255, int(r * 1.24 + 26))
                g = min(255, int(g * 1.24 + 26))
                b = min(255, int(b * 1.24 + 26))
                spans.append(f'<span style="color:rgb({r},{g},{b})">{html_lib.escape(ch)}</span>')
        color_rows.append("".join(spans))
    color_html = "\n".join(color_rows)

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html_lib.escape(title)}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #040406;
      color: #efe8d6;
      font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      overflow-x: auto;
    }}
    .toolbar {{
      position: fixed;
      top: 12px;
      right: 14px;
      display: flex;
      gap: 8px;
      background: rgba(18, 18, 22, 0.86);
      border: 1px solid #2b2b34;
      padding: 6px 10px;
      border-radius: 999px;
      backdrop-filter: blur(8px);
      z-index: 20;
      opacity: 0.35;
      transition: opacity 0.2s;
    }}
    .toolbar:hover {{ opacity: 1; }}
    .toolbar button {{
      background: #17171d;
      color: #e5e7eb;
      border: 1px solid #32323d;
      border-radius: 999px;
      padding: 4px 10px;
      font-size: 11px;
      cursor: pointer;
      font-family: system-ui, sans-serif;
    }}
    .toolbar button.active {{
      background: #8b5cf6;
      border-color: #a78bfa;
      color: #ffffff;
    }}
    .stage {{
      padding: 12px 18px;
      display: flex;
      justify-content: center;
      align-items: center;
    }}
    pre#asciiCanvas {{
      font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
      font-size: 8.5px;
      line-height: 1.0;
      letter-spacing: 0.35px;
      white-space: pre;
      user-select: all;
      text-shadow: 0 0 8px rgba(239, 232, 214, 0.14);
    }}
  </style>
</head>
<body>
  <div class="toolbar">
    <button class="active" data-mode="color">Photo Color</button>
    <button data-mode="cream">Warm Terminal</button>
    <button data-mode="white">Pure White</button>
    <button data-mode="purple">BTS Purple</button>
    <button id="replayBtn">Replay Typewriter</button>
    <button id="copyBtn">Copy ASCII</button>
    <button id="fsBtn">Fullscreen</button>
  </div>

  <div class="stage">
    <pre id="asciiCanvas"></pre>
  </div>

  <script>
    const plainAscii = {json_dumps_safe(plain_text)};
    const colorHtml = {json_dumps_safe(color_html)};
    const canvas = document.getElementById("asciiCanvas");
    const lines = plainAscii.split("\\n");
    let timer = null;
    let currentMode = "cream";

    function applyPalette(mode) {{
      currentMode = mode;
      if (timer) {{ clearInterval(timer); timer = null; }}
      document.querySelectorAll(".toolbar button[data-mode]").forEach(b => {{
        b.classList.toggle("active", b.dataset.mode === mode);
      }});
      if (mode === "color") {{
        canvas.innerHTML = colorHtml;
        return;
      }}
      const colors = {{
        cream: "#efe8d6",
        white: "#ffffff",
        purple: "#d8b4fe"
      }};
      canvas.style.color = colors[mode] || "#efe8d6";
      canvas.textContent = plainAscii;
    }}

    function playTypewriter() {{
      if (timer) clearInterval(timer);
      if (currentMode === "color") applyPalette("cream");
      canvas.textContent = "";
      let idx = 0;
      timer = setInterval(() => {{
        if (idx >= lines.length) {{
          clearInterval(timer);
          timer = null;
          return;
        }}
        canvas.textContent += (idx > 0 ? "\\n" : "") + lines[idx];
        idx++;
      }}, 18);
    }}

    document.querySelectorAll(".toolbar button[data-mode]").forEach(btn => {{
      btn.addEventListener("click", () => applyPalette(btn.dataset.mode));
    }});
    document.getElementById("replayBtn").addEventListener("click", playTypewriter);
    document.getElementById("copyBtn").addEventListener("click", async () => {{
      await navigator.clipboard.writeText(plainAscii);
      const b = document.getElementById("copyBtn");
      b.textContent = "Copied!";
      setTimeout(() => b.textContent = "Copy ASCII", 1400);
    }});
    document.getElementById("fsBtn").addEventListener("click", () => {{
      if (!document.fullscreenElement) document.documentElement.requestFullscreen();
      else document.exitFullscreen();
    }});

    applyPalette("color");
  </script>
</body>
</html>
"""
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)


def print_terminal(lines: list[str], bgr_small: np.ndarray, animate: bool = False, color: bool = False) -> None:
    if os.name == "nt":
        os.system("")
    for r_idx, line in enumerate(lines):
        if color:
            out_chars = []
            for c_idx, ch in enumerate(line):
                if ch == " ":
                    out_chars.append(" ")
                else:
                    b, g, r = [int(x) for x in bgr_small[r_idx, c_idx]]
                    r = min(255, int(r * 1.24 + 26))
                    g = min(255, int(g * 1.24 + 26))
                    b = min(255, int(b * 1.24 + 26))
                    out_chars.append(f"\x1b[38;2;{r};{g};{b}m{ch}")
            sys.stdout.write("".join(out_chars) + "\x1b[0m\n")
        else:
            sys.stdout.write(f"\x1b[38;2;239;232;214m{line}\x1b[0m\n")
        if animate:
            sys.stdout.flush()
            time.sleep(0.015)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate crisp ASCII code portrait from photo.")
    parser.add_argument("--image", default=DEFAULT_IMAGE, help="Path to source image")
    parser.add_argument("--cols", type=int, default=160, help="Output width in characters")
    parser.add_argument("--animate", action="store_true", help="Print line-by-line animation in terminal")
    parser.add_argument("--color", action="store_true", help="Use ANSI true-color in terminal")
    parser.add_argument("--no-print", action="store_true", help="Only export TXT, PNG, and HTML files")
    args = parser.parse_args()

    bgr = cv2.imread(args.image)
    if bgr is None:
        raise FileNotFoundError(f"Could not read image: {args.image}")

    os.makedirs(OUT_DIR, exist_ok=True)
    norm, resized_bgr = enhance_portrait_for_ascii(bgr, cols=args.cols)
    lines = to_ascii_grid(norm)

    txt_path = os.path.join(OUT_DIR, "jungkook_ascii.txt")
    png_path = os.path.join(OUT_DIR, "jungkook_ascii.png")
    color_png_path = os.path.join(OUT_DIR, "jungkook_ascii_color.png")
    html_path = os.path.join(OUT_DIR, "jungkook_ascii.html")

    with open(txt_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    render_ascii_png(lines, png_path)
    render_ascii_png(lines, color_png_path, bgr_small=resized_bgr)
    write_html_viewer(lines, resized_bgr, html_path)

    if not args.no_print:
        print_terminal(lines, resized_bgr, animate=args.animate, color=args.color)

    print(f"\nGenerated ASCII portrait ({len(lines)} rows x {args.cols} cols):")
    print(f"  TXT       : {txt_path}")
    print(f"  PNG       : {png_path}")
    print(f"  COLOR PNG : {color_png_path}")
    print(f"  HTML      : {html_path}")


if __name__ == "__main__":
    main()
