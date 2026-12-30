from PIL import Image, ImageDraw, ImageFont
import os


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SALMON = (244, 164, 132)  # approx background from hero
DARK = (31, 41, 55)        # dark navy/black for outlines
YELLOW = (251, 191, 36)    # coin
WHITE = (255, 255, 255)
GRAY = (156, 163, 175)
RED = (239, 68, 68)


def rounded_rect(draw, xy, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_robot_head(draw, cx, cy, size=220, dead=False):
    """Draw a simple robot head centered at (cx, cy)."""
    half = size // 2
    x1, y1 = cx - half, cy - half
    x2, y2 = cx + half, cy + half
    # Head
    rounded_rect(draw, (x1, y1, x2, y2), radius=30, fill=WHITE, outline=DARK, width=6)
    # Antenna
    draw.line([(cx, y1 - 25), (cx, y1)], fill=DARK, width=6)
    draw.ellipse([(cx - 8, y1 - 35), (cx + 8, y1 - 25)], fill=RED, outline=DARK, width=3)
    # Eyes
    eye_y = cy - 10
    if dead:
        # X eyes
        draw.line([(cx - 35, eye_y - 15), (cx - 15, eye_y + 15)], fill=DARK, width=5)
        draw.line([(cx - 35, eye_y + 15), (cx - 15, eye_y - 15)], fill=DARK, width=5)
        draw.line([(cx + 15, eye_y - 15), (cx + 35, eye_y + 15)], fill=DARK, width=5)
        draw.line([(cx + 15, eye_y + 15), (cx + 35, eye_y - 15)], fill=DARK, width=5)
    else:
        draw.ellipse([(cx - 45, eye_y - 20), (cx - 5, eye_y + 20)], fill=WHITE, outline=DARK, width=4)
        draw.ellipse([(cx - 30, eye_y - 5), (cx - 18, eye_y + 7)], fill=DARK)
        draw.ellipse([(cx + 5, eye_y - 20), (cx + 45, eye_y + 20)], fill=WHITE, outline=DARK, width=4)
        draw.ellipse([(cx + 20, eye_y - 5), (cx + 32, eye_y + 7)], fill=DARK)


def draw_coin(draw, cx, cy, r=55, text="$40"):
    draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], fill=YELLOW, outline=DARK, width=5)
    try:
        font = ImageFont.truetype("arial.ttf", 42)
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw / 2, cy - th / 2 - 6), text, font=font, fill=DARK)


def make_logo(size=512):
    img = Image.new("RGB", (size, size), SALMON)
    draw = ImageDraw.Draw(img)
    # Draw two small robot heads facing each other, sharing a coin
    draw_robot_head(draw, size // 2 - 80, size // 2 - 40, size=160, dead=True)
    draw_robot_head(draw, size // 2 + 80, size // 2 - 40, size=160, dead=False)
    draw_coin(draw, size // 2, size // 2 + 120, r=45, text="$40")
    return img


def make_social_preview():
    hero = Image.open(os.path.join(OUT_DIR, "hero.png"))
    hero = hero.resize((1280, 640), Image.LANCZOS)
    return hero


if __name__ == "__main__":
    logo = make_logo(512)
    logo.save(os.path.join(OUT_DIR, "logo.png"), "PNG")
    sp = make_social_preview()
    sp.save(os.path.join(OUT_DIR, "social-preview.png"), "PNG")
    print("Generated logo.png and social-preview.png")
