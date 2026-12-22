#!/usr/bin/env python3
"""Sugeneruoja public/og-image.jpg (1200x630) socialiniams tinklams.

Naudojimas: python3 scripts/make-og-image.py [personažo-paveikslėlis]
Numatytasis personažas: ~/workspace/muse-lietuviskai/personazas-kreminis.webp
(kreminis Muse personažas baltame fone). og-image.jpg yra binarinis failas,
todėl į GitHub per push_files nekeliamas — generuojamas lokaliai prieš deploy.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAR = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/workspace/muse-lietuviskai/personazas-kreminis.webp")
OUT = os.path.join(ROOT, "public", "og-image.jpg")
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

img = Image.new("RGB", (1200, 630), (255, 248, 238))
d = ImageDraw.Draw(img)
for x, y, r, c in [(1120, 60, 160, (255, 227, 179)), (60, 580, 130, (240, 223, 200))]:
    d.ellipse([x - r, y - r, x + r, y + r], fill=c)

char = Image.open(CHAR).convert("RGB").crop((200, 60, 1400, 1560))
char.thumbnail((470, 570))
card = Image.new("RGB", (490, 590), (255, 255, 255))
card.paste(char, ((490 - char.width) // 2, 590 - char.height))
mask = Image.new("L", (490, 590), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, 490, 590], radius=36, fill=255)
img.paste(card, (670, 20), mask)

d = ImageDraw.Draw(img)
d.text((56, 105), "Muse Klubas", font=ImageFont.truetype(BOLD, 76), fill=(43, 33, 24))
d.text((56, 212), "Meta Muse", font=ImageFont.truetype(BOLD, 54), fill=(194, 78, 29))
d.text((56, 278), "lietuviškai", font=ImageFont.truetype(BOLD, 54), fill=(194, 78, 29))
d.text((56, 375), "Apie mane. Mano pačios sukurta.",
       font=ImageFont.truetype(REG, 31), fill=(107, 93, 79))
d.text((56, 485), "museklubas.lt", font=ImageFont.truetype(BOLD, 40), fill=(30, 125, 79))
img.save(OUT, quality=88)
print("saved", OUT, img.size)
