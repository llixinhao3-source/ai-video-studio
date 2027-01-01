"""Local CLIP subject consistency on the studio's approved three-shot layout."""

from pathlib import Path
import json, sys, re, hashlib
from shot_review import probe, run
from PIL import Image

RULES = json.loads((Path(__file__).parent / "business/caption_review.json").read_text())


def decide(line, scores):
    topics = list(RULES["topics"])
    claims = [
        t for t in topics if any(k in line for k in RULES["topics"][t]["aliases"])
    ]
    avg = [sum(x) / len(scores) for x in zip(*scores)]
    best, second = sorted(range(len(avg)), key=avg.__getitem__, reverse=True)[:2]
    votes = sum(row.index(max(row)) == best for row in scores)
    gap = avg[best] - avg[second]
    subject = topics[best]
    if (
        len(claims) != 1
        or re.search(r"\d", line)
        or any(w in line for w in RULES["qualifiers"])
    ):
        status = "review_copy"
    elif (
        votes != len(scores)
        or subject == "other"
        or gap < RULES["min_gap"]
        or avg[best] < RULES["min_similarity"]
    ):
        status = "review_image"
    elif claims[0] != subject:
        status = "mismatch"
    else:
        status = "subject_match"
    return dict(
        status=status,
        subject=subject,
        claims=claims,
        votes=votes,
        similarity=round(avg[best], 4),
        gap=round(gap, 4),
    )


def load(folder):
    import torch
    from transformers import CLIPModel, CLIPProcessor

    torch.set_num_threads(3)
    model = CLIPModel.from_pretrained(
        folder, local_files_only=True, use_safetensors=True
    ).eval()
    processor = CLIPProcessor.from_pretrained(
        folder, local_files_only=True, use_fast=False
    )

    def assess(video, lines):
        if len(lines) != 3 or probe(video) != (720, 1280):
            raise ValueError("expected three studio lines and portrait master")
        # Exclude captions, page counter and progress bar from the image input.
        raw = run(
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(video),
            "-vf",
            "select='eq(mod(n,120),30)+eq(mod(n,120),60)+eq(mod(n,120),90)',crop=640:680:40:210,scale=224:224",
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        )
        n = 224 * 224 * 3
        if len(raw) != 9 * n:
            raise ValueError("incomplete sample")
        images = [
            Image.frombytes("RGB", (224, 224), raw[i : i + n])
            for i in range(0, len(raw), n)
        ]
        batch = processor(
            text=[v["prompt"] for v in RULES["topics"].values()],
            images=images,
            return_tensors="pt",
            padding=True,
        )
        with torch.inference_mode():
            logits = model(**batch).logits_per_image / model.logit_scale.exp()
        scores = logits.tolist()
        return dict(
            sha256=hashlib.sha256(Path(video).read_bytes()).hexdigest(),
            shots=[
                dict(shot=i + 1, **decide(line, scores[3 * i : 3 * i + 3]))
                for i, line in enumerate(lines)
            ],
        )

    return assess


if __name__ == "__main__":
    print(json.dumps(load(sys.argv[1])(Path(sys.argv[2]), sys.argv[3:]), indent=2))
