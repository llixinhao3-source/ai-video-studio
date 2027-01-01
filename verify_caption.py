from caption_review import load
from project_preview import render, digest
from pathlib import Path
import tempfile, json, sys


def run(model, assets):
    assess = load(model)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for label, lines in [
            ("coffee", ["午后咖啡", "圆形挂钟", "无糖咖啡"]),
            ("clock", ["圆形挂钟", "午后咖啡", "留一刻给自己"]),
        ]:
            photo = Path(assets) / (label + ".png")
            path = Path(tmp) / (label + ".mp4")
            render(photo, digest(photo.read_bytes()), lines, path)
            report = assess(path, lines)
            rows.append(dict(asset=label, lines=lines, **report))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(*sys.argv[1:]), ensure_ascii=False, indent=2))
