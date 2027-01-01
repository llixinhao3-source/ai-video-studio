"""Align spoken words, visual subjects and approved local asset candidates."""

import argparse, json, re
from pathlib import Path
from speech import transcript
from storyboard import analyze

RULES = json.loads(
    Path(__file__).with_name("business").joinpath("voice.json").read_text()
)


def writer(folder):
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM

    tok = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        folder, use_safetensors=True, local_files_only=True
    ).eval()

    def generate(subject, spoken):
        prompt = tok.apply_chat_template(
            [
                dict(role="system", content=RULES["instruction"]),
                dict(role="user", content=f"主体：{subject}。口播：{spoken}"),
            ],
            tokenize=False,
            add_generation_prompt=True,
        )
        batch = tok(prompt, return_tensors="pt")
        with torch.inference_mode():
            seq = model.generate(**batch, do_sample=False, max_new_tokens=28)
        return tok.decode(
            seq[0, batch.input_ids.shape[1] :], skip_special_tokens=True
        ).strip(' \n“”"。')

    return generate


def direct(shots, words, generate):
    start = 0
    for s in shots:
        spoken = "".join(word for ms, word in words if start <= ms < s["end"])
        start = s["end"]
        matches = s.pop("matches", [])
        s.update(speech=spoken, text="", status="review")
        subject = RULES["subjects"].get(s["label"])
        mentioned = {name for name in RULES["subjects"].values() if name in spoken}
        if not subject or mentioned != {subject} or re.search("不是|并非|没有", spoken):
            continue
        if matches:
            score, key = matches[0]
            if score >= RULES["min_match"] and (
                len(matches) == 1 or score - matches[1][0] >= RULES["min_gap"]
            ):
                s.update(asset=key, match=round(score, 4))
        line = generate(subject, spoken)
        allowed = {prefix + subject for prefix in RULES["prefixes"]}
        allowed.add(spoken)
        if (
            line in allowed
            and subject in line
            and re.fullmatch(r"[一-鿿，！？、]{1,14}", line)
        ):
            s.update(status="draft", text=line)
        elif len(spoken) <= 14:
            s.update(status="transcript", text=spoken)
    return dict(version=4, shots=shots)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("video", "clip", "qwen"):
        p.add_argument(arg, type=Path)
    p.add_argument("--whisper", default="small")
    p.add_argument("--assets", type=Path, nargs="*", default=[])
    args = p.parse_args()
    shots = analyze(args.video, args.clip, args.assets)["shots"]
    words = transcript(args.video, args.whisper)
    print(
        json.dumps(
            direct(shots, words, writer(args.qwen)), ensure_ascii=False, indent=2
        )
    )
