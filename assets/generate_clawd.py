#!/usr/bin/env python3
"""
Generates clawd.gif — a small, cute, orange pixel-art blob mascot
with an idle bounce, occasional blink, and subtle sway.
Pillow only. No external assets.
"""

import math
from PIL import Image, ImageDraw

# ---------- Config ----------
GRID = 32          # low-res pixel-art canvas (drawn crisp, then upscaled)
SCALE = 4          # -> 128x128 final size
SIZE = GRID * SCALE
FRAMES = 24        # total animation frames
FPS = 10           # -> 2.4s loop
DURATION_MS = int(1000 / FPS)

# Palette (RGBA)
BODY_DARK   = (188, 84, 26, 255)
BODY_MID    = (219, 118, 45, 255)
BODY_LIGHT  = (240, 152, 78, 255)
BODY_HILITE = (250, 188, 128, 255)
EYE_COLOR   = (40, 22, 14, 255)
CHEEK       = (233, 96, 60, 130)
FOOT_COLOR  = (170, 76, 24, 255)

CX, CY = GRID // 2, GRID // 2 + 3


def draw_blob(draw, t):
    """Draw one frame of the mascot at low-res onto `draw`, driven by t in [0,1)."""
    bounce = math.sin(t * 2 * math.pi)
    sway = math.sin(t * 2 * math.pi + 0.6) * 0.6

    # Squash & stretch
    stretch = 1.0 + 0.10 * bounce
    squash = 1.0 - 0.10 * bounce

    base_rx, base_ry = 8, 7
    rx = base_rx * squash
    ry = base_ry * stretch

    offset_y = -bounce * 2.2
    offset_x = sway

    cx = CX + offset_x
    cy = CY + offset_y

    # Feet
    foot_y = int(cy + ry - 1)
    if bounce < 0.4:
        draw.rectangle(
            [cx - 5, foot_y, cx - 3, foot_y + 1],
            fill=FOOT_COLOR
        )
        draw.rectangle(
            [cx + 3, foot_y, cx + 5, foot_y + 1],
            fill=FOOT_COLOR
        )

    # Main body
    bbox = [cx - rx, cy - ry, cx + rx, cy + ry]
    draw.ellipse(bbox, fill=BODY_MID)

    # Bottom shading
    shade_bbox = [cx - rx, cy - ry * 0.1, cx + rx, cy + ry]
    draw.ellipse(shade_bbox, fill=BODY_DARK)
    draw.ellipse(
        [cx - rx, cy - ry, cx + rx, cy + ry * 0.55],
        fill=BODY_MID
    )

    # Top highlight
    hi_bbox = [
        cx - rx * 0.55,
        cy - ry * 0.9,
        cx + rx * 0.15,
        cy - ry * 0.25,
    ]
    draw.ellipse(hi_bbox, fill=BODY_LIGHT)

    small_hi = [
        cx - rx * 0.35,
        cy - ry * 0.75,
        cx - rx * 0.05,
        cy - ry * 0.45,
    ]
    draw.ellipse(small_hi, fill=BODY_HILITE)

    # Tiny quirky antenna nub
    nub_x = cx - rx * 0.1
    nub_top = cy - ry - 2

    draw.rectangle(
        [nub_x - 0.5, nub_top, nub_x + 0.5, cy - ry],
        fill=BODY_DARK
    )

    draw.ellipse(
        [nub_x - 1, nub_top - 1.5, nub_x + 1, nub_top + 0.5],
        fill=BODY_MID
    )

    return cx, cy, rx, ry


def draw_face(draw, cx, cy, rx, ry, blink):
    eye_dx = rx * 0.42
    eye_dy = -ry * 0.05
    eye_y = cy + eye_dy

    if blink:
        # Closed eyes
        draw.line(
            [
                cx - eye_dx - 1.2,
                eye_y,
                cx - eye_dx + 1.2,
                eye_y,
            ],
            fill=EYE_COLOR,
            width=1,
        )

        draw.line(
            [
                cx + eye_dx - 1.2,
                eye_y,
                cx + eye_dx + 1.2,
                eye_y,
            ],
            fill=EYE_COLOR,
            width=1,
        )
    else:
        r = 1.1

        draw.ellipse(
            [
                cx - eye_dx - r,
                eye_y - r,
                cx - eye_dx + r,
                eye_y + r,
            ],
            fill=EYE_COLOR,
        )

        draw.ellipse(
            [
                cx + eye_dx - r,
                eye_y - r,
                cx + eye_dx + r,
                eye_y + r,
            ],
            fill=EYE_COLOR,
        )

    # Blush cheeks
    cheek_r = 1.6
    cheek_y = cy + ry * 0.28

    draw.ellipse(
        [
            cx - eye_dx - cheek_r - 1,
            cheek_y - cheek_r,
            cx - eye_dx + cheek_r - 1,
            cheek_y + cheek_r,
        ],
        fill=CHEEK,
    )

    draw.ellipse(
        [
            cx + eye_dx - cheek_r + 1,
            cheek_y - cheek_r,
            cx + eye_dx + cheek_r + 1,
            cheek_y + cheek_r,
        ],
        fill=CHEEK,
    )

    # Tiny smile
    mouth_y = cy + ry * 0.42

    draw.arc(
        [
            cx - 2.3,
            mouth_y - 1.5,
            cx + 2.3,
            mouth_y + 2.0,
        ],
        start=20,
        end=160,
        fill=EYE_COLOR,
        width=1,
    )


def should_blink(frame_index, total_frames):
    """Blink briefly once per loop, near frame ~60% through the cycle."""
    blink_start = int(total_frames * 0.55)
    blink_len = 2

    return blink_start <= frame_index < blink_start + blink_len


def render_frame(frame_index):
    t = frame_index / FRAMES

    low = Image.new(
        "RGBA",
        (GRID, GRID),
        (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(low)

    cx, cy, rx, ry = draw_blob(d, t)

    blink = should_blink(frame_index, FRAMES)

    draw_face(
        d,
        cx,
        cy,
        rx,
        ry,
        blink
    )

    # Crisp pixel-art upscale
    high = low.resize(
        (SIZE, SIZE),
        Image.NEAREST
    )

    return high


def build_gif(path="clawd.gif"):
    frames_rgba = [
        render_frame(i)
        for i in range(FRAMES)
    ]

    # Let Pillow handle the final GIF conversion.
    final_frames = []

    for f in frames_rgba:
        pal_img = f.convert("RGBA")
        final_frames.append(pal_img)

    final_frames[0].save(
        path,
        save_all=True,
        append_images=final_frames[1:],
        duration=DURATION_MS,
        loop=0,
        disposal=2,
        transparency=0,
        optimize=True,
        format="GIF",
    )


if __name__ == "__main__":
    build_gif("assets/clawd.gif")
    print("Saved assets/clawd.gif")
