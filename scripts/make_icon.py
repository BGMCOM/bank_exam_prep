# -*- coding: utf-8 -*-
"""生成应用图标 bank_prep.ico（蓝底白色“银”字）。失败不影响快捷方式创建。"""
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow 不可用，跳过图标生成")
    raise SystemExit(0)

ROOT = Path(__file__).resolve().parents[1]
img = Image.new("RGB", (256, 256), (29, 111, 224))
d = ImageDraw.Draw(img)
d.rounded_rectangle([6, 6, 250, 250], radius=52, fill=(29, 111, 224))
try:
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 150)
    d.text((128, 124), "银", font=font, fill=(255, 255, 255), anchor="mm")
except Exception:
    d.rectangle([96, 70, 160, 180], fill=(255, 255, 255))
out = ROOT / "bank_prep.ico"
img.save(out, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icon:", out)
