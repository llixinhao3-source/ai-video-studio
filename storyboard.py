"""Local shot detection, contrastive image/text scoring and draft composition."""

import argparse, json, subprocess
from pathlib import Path

RULES = json.loads(
    Path(__file__).with_name("business").joinpath("shots.json").read_text()
)


def boundaries(deltas, total):
    if not 800 <= total <= 30000:
        raise ValueError("expected 0.8–30 seconds")
    cuts = []
    for index, delta in enumerate(deltas, 1):
        at = index * 100
        if (
            delta >= RULES["cut"]
            and at - (cuts[-1] if cuts else 0) >= 800
            and total - at >= 800
        ):
            cuts.append(at)
    if len(cuts) > 7:
        raise ValueError("more than eight shots")
    return cuts + [total]


def frames(path):
    import numpy as np

    def run(args):
        return subprocess.check_output(args, timeout=45)

    src = str(path.resolve(strict=True))
    total = round(
        1000
        * float(
            run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-protocol_whitelist",
                    "file",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=duration",
                    "-of",
                    "csv=p=0",
                    src,
                ]
            )
        )
    )
    boundaries([], total)
    data = run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-i",
            src,
            "-an",
            "-vf",
            "fps=10,scale=224:224",
            "-frames:v",
            "300",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    images = np.frombuffer(data, dtype=np.uint8).reshape(-1, 224, 224, 3)
    if abs(len(images) * 100 - total) > 100:
        raise ValueError("incomplete decode")
    delta = (
        np.abs(np.diff(images[:, ::7, ::7].astype(float), axis=0)).mean(axis=(1, 2, 3))
        / 255
    )
    ends = boundaries(delta, total)
    samples = [
        images[int((start + (end - start) * t) / 100)]
        for start, end in zip([0] + ends, ends)
        for t in (0.25, 0.5, 0.75)
    ]
    return ends, samples


def compose(end, probs, similarities, winners):
    order = sorted(range(len(probs)), key=probs.__getitem__, reverse=True)
    i, j = order[:2]
    key, _, line = RULES["labels"][i]
    gap = probs[i] - probs[j]
    review = (
        not line
        or gap < RULES["margin"]
        or similarities[i] < RULES["min_similarity"]
        or winners.count(i) < 2
    )
    return dict(
        end=end,
        label="review" if review else key,
        text="" if review else line,
        margin=round(gap, 4),
        similarity=round(similarities[i], 4),
        votes=winners.count(i),
    )


def analyze(path, model_dir, assets=()):
    import torch
    from transformers import CLIPModel, CLIPProcessor

    torch.set_num_threads(4)
    ends, samples = frames(path)
    model = CLIPModel.from_pretrained(
        model_dir, local_files_only=True, use_safetensors=True
    ).eval()
    processor = CLIPProcessor.from_pretrained(
        model_dir, local_files_only=True, use_fast=False
    )
    from PIL import Image
    import hashlib

    if len(assets) > 16:
        raise ValueError("up to 16 images")
    catalog = []
    for asset in assets:
        with Image.open(asset) as im:
            if im.format not in ("JPEG", "PNG") or im.width * im.height > 12000000:
                raise ValueError("expected JPEG or PNG under 12 MP")
            samples.append(im.convert("RGB"))
        catalog.append(hashlib.sha256(asset.read_bytes()).hexdigest())
    batch = processor(
        text=[row[1] for row in RULES["labels"]],
        images=samples,
        return_tensors="pt",
        padding=True,
    )
    with torch.inference_mode():
        output = model(**batch)
        n = len(ends) * 3
        logits = output.logits_per_image[:n].reshape(len(ends), 3, -1)
        sims = logits / model.logit_scale.exp()
    shots = [
        compose(
            end,
            score.softmax(-1).mean(0).tolist(),
            sim.mean(0).tolist(),
            score.argmax(-1).tolist(),
        )
        for end, score, sim in zip(ends, logits, sims)
    ]
    if assets:
        scores = output.image_embeds[:n] @ output.image_embeds[n:].T
        for shot, values in zip(
            shots, scores.reshape(len(ends), 3, -1).mean(1).tolist()
        ):
            shot["matches"] = sorted(zip(values, catalog), reverse=True)
    return dict(version=3, shots=shots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("model", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.video, args.model), ensure_ascii=False, indent=2))
