"""Render approved copy on a local still, without audio or external calls."""

import hashlib, io, json, os, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from narration import duration


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def render(candidate, asset, lines, output):
    raw = Path(candidate).read_bytes()
    if digest(raw) != asset:
        raise ValueError("asset changed")
    if len(lines) != 3 or any(
        not s.strip() or len(s) > 14 or not s.isprintable() for s in lines
    ):
        raise ValueError("invalid copy")
    fontpath = os.environ.get("PREVIEW_FONT") or next(
        (
            f
            for f in (
                "/System/Library/Fonts/STHeiti Medium.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            )
            if Path(f).exists()
        ),
        None,
    )
    if not fontpath:
        raise ValueError("set PREVIEW_FONT to a Chinese font")

    def font(n):
        return ImageFont.truetype(fontpath, n)

    out = Path(output).resolve()
    if out.exists():
        raise FileExistsError(out)
    with Image.open(io.BytesIO(raw)) as src:
        if src.width * src.height > 12000000:
            raise ValueError("oversize")
        picture = ImageOps.contain(src.convert("RGB"), (640, 680))
    with tempfile.TemporaryDirectory() as folder:
        for i, line in enumerate(lines):
            bg, ink = [
                ("#F6EFDD", "#332318"),
                ("#1B3937", "#F7F2E7"),
                ("#ECD7BC", "#392111"),
            ][i]
            page = Image.new("RGB", (720, 1280), bg)
            pen = ImageDraw.Draw(page)
            pen.text((48, 90), "STUDIO    /    PREVIEW", ink, font(24))
            pen.text((580, 90), f"0{i + 1} / 03", ink, font(24))
            pen.line((48, 150, 672, 150), ink, 2)
            page.paste(picture, ((720 - picture.width) // 2, 550 - picture.height // 2))
            size = 66
            while pen.textlength(line, font=font(size)) > 620:
                size -= 1
            pen.text((360, 980), line, ink, font(size), anchor="mm")
            for j in range(3):
                pen.rectangle(
                    (48 + j * 210, 1140, 238 + j * 210, 1140 + (8 if i == j else 2)),
                    ink,
                )
            page.save(Path(folder) / f"{i}.png")
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-framerate",
                "1/5",
                "-start_number",
                "0",
                "-i",
                folder + "/%d.png",
                "-vf",
                "fps=24,format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-movflags",
                "+faststart",
                "-an",
                str(out),
            ],
            check=True,
            timeout=90,
        )
    seconds = duration(out)
    if abs(seconds - 15) > 0.05:
        raise ValueError("duration mismatch")
    return dict(seconds=seconds, sha256=digest(out.read_bytes()), asset=asset)


if __name__ == "__main__":
    print(json.dumps(render(**json.load(sys.stdin))))
