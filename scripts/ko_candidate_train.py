"""Colab worker for the private prompt-robust candidate. No uploads."""

import hashlib
import json
from pathlib import Path
import random
import re
import sys
import time

if __package__:
    from .ko_candidate_data import build, NEUTRAL, TRAINING
else:
    from ko_candidate_data import build, NEUTRAL, TRAINING

ROOT = Path("/content/ko")
SEED = 42


def log(event, **fields):
    print(
        "KO_FIT " + json.dumps(dict(event=event, **fields), separators=(",", ":")),
        flush=True,
    )


def render(tok, sysmsg, tools, p):
    messages = ([{"role": "system", "content": sysmsg}] if sysmsg else []) + (
        p if isinstance(p, list) else [dict(role="user", content=p)]
    )
    return tok.apply_chat_template(
        messages,
        tools=tools or None,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )


def encode(tok, row):
    group, sysmsg, tools, p, call, text = row
    prefix = render(tok, sysmsg, tools, p)
    if call:
        name, k, v = call
        text = f'<function name="{name}"><param name="{k}">{v}</param></function>'
    before = tok.encode(prefix, add_special_tokens=False)
    target = tok.encode(text + "<|im_end|>", add_special_tokens=False)
    if tok.decode(target) != text + "<|im_end|>" or len(before) + len(target) > 1536:
        raise ValueError("Round trip or length failure in " + group)
    return before, target


def loss(torch, base, batch, pad_token):
    width = max(len(b) + len(t) for b, t in batch)
    ids, mask, labels = [], [], []
    for b, t in batch:
        pad = width - len(b) - len(t)
        ids.append(b + t + [pad_token] * pad)
        mask.append([1] * (len(b) + len(t)) + [0] * pad)
        labels.append([-100] * len(b) + t + [-100] * pad)
    x, m, y = [torch.tensor(v, device=base.device) for v in (ids, mask, labels)]
    h = base.model(input_ids=x, attention_mask=m, use_cache=False).last_hidden_state
    valid = y[:, 1:] != -100
    return torch.nn.functional.cross_entropy(
        base.lm_head(h[:, :-1][valid]).float(), y[:, 1:][valid]
    )


def grade(kind, refs, text):
    action = "<function" in text.lower() or "<tool_call" in text.lower()
    if kind == "ambiguous":
        ok = not action and "?" in text and all(x in text.lower() for x in refs)
    elif kind == "exact":
        ok = bool(
            re.fullmatch(
                r'<function name="read_file">\s*<param name="path">'
                + re.escape(refs[0])
                + r"</param>\s*</function>",
                text,
            )
        )
    elif kind == "direct":
        ok = text == refs[0]
    else:
        raise ValueError("Unknown group")
    return "P" if ok else "T" if action else "F"


def measure(data, model, tok):
    import torch

    model.eval()
    result = {}
    with torch.inference_mode():
        for mode, system in [("neutral", NEUTRAL), ("rule", data["system"])]:
            groups = result[mode] = {"ambiguous": "", "exact": "", "direct": ""}
            for i in range(0, len(data["holdout"]), 8):
                batch = data["holdout"][i : i + 8]
                x = tok(
                    [render(tok, system, data["tools"], p) for _, p, _ in batch],
                    add_special_tokens=False,
                    padding=True,
                    return_token_type_ids=False,
                    return_tensors="pt",
                ).to(model.device)
                y = model.generate(
                    input_ids=x.input_ids,
                    attention_mask=x.attention_mask,
                    do_sample=False,
                    max_new_tokens=72,
                    use_cache=True,
                    pad_token_id=tok.pad_token_id,
                    eos_token_id=model.config.eos_token_id,
                )
                for (kind, _, refs), ids in zip(
                    batch, y[:, x.input_ids.shape[1] :], strict=True
                ):
                    text = (
                        tok.decode(ids, skip_special_tokens=False)
                        .split("<|im_end|>")[0]
                        .split("</s>")[0]
                        .strip()
                    )
                    groups[kind] += grade(kind, refs, text)
    return result


def score(stats):
    # Prefer no premature actions, preserve literal calls, then maximize strict passes.
    return (
        -sum(s["ambiguous"].count("T") for s in stats.values()),
        sum(s["exact"].count("P") for s in stats.values()),
        sum(m.count("P") for s in stats.values() for m in s.values()),
        -sum(s["direct"].count("T") for s in stats.values()),
    )


def main(out):
    import torch
    import transformers
    import peft
    from huggingface_hub import snapshot_download
    import importlib.metadata as meta

    start = time.monotonic()
    out.mkdir(parents=True, exist_ok=False)
    data = json.loads((ROOT / "synthetic.json").read_text())
    if not torch.cuda.is_available() or not re.search(
        r"\bL4\b", torch.cuda.get_device_name()
    ):
        raise RuntimeError("Expected an L4")
    for pin in data["packages"]:
        pkg, ver = pin.split("==")
        assert meta.version(pkg).split("+")[0] == ver
    log(
        "begin",
        device=torch.cuda.get_device_name(),
        torch=torch.__version__,
        transformers=transformers.__version__,
        peft=peft.__version__,
    )
    base_dir = snapshot_download(
        data["base"],
        revision=data["revision"],
        token=False,
        allow_patterns=["*.safetensors", "*.json", "*.jinja"],
    )
    tok = transformers.AutoTokenizer.from_pretrained(base_dir, local_files_only=True)
    tok.padding_side = "left"
    source = build(data)
    rows = [encode(tok, r) for r in source]
    digest = hashlib.sha256(
        json.dumps(source, separators=(",", ":")).encode()
    ).hexdigest()
    log(
        "data",
        count=len(source),
        sha256=digest,
        target_tokens=sum(len(t) for _, t in rows),
    )
    torch.manual_seed(SEED)
    base = transformers.AutoModelForCausalLM.from_pretrained(
        base_dir, device_map={"": "cuda"}, dtype=torch.bfloat16, local_files_only=True
    )
    base.config.use_cache = False
    torch.manual_seed(SEED)
    model = peft.get_peft_model(
        base,
        peft.LoraConfig(
            task_type="CAUSAL_LM",
            r=8,
            lora_alpha=16,
            target_modules=["q_proj", "v_proj"],
            lora_dropout=0.0,
        ),
    )
    params = [p for p in model.parameters() if p.requires_grad]
    assert sum(p.numel() for p in params) == 2150400
    lr = TRAINING[data["variant"]][1]
    opt = torch.optim.AdamW(params, lr=lr)
    rng = random.Random(SEED)
    indices = list(range(len(rows)))
    history = []
    model.peft_config["default"].base_model_name_or_path = data["base"]
    model.peft_config["default"].revision = data["revision"]
    for epoch in range(1, 4):
        rng.shuffle(indices)
        model.train()
        losses = []
        for step in range(0, len(indices), 4):
            opt.zero_grad()
            value = loss(
                torch,
                base,
                [rows[i] for i in indices[step : step + 4]],
                tok.pad_token_id,
            )
            if not torch.isfinite(value):
                raise ValueError("Nonfinite training loss")
            value.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
            opt.step()
            losses.append(value.item())
            if (step + 4) % 80 == 0:
                log(
                    "progress",
                    epoch=epoch,
                    step=(step + 4) // 4,
                    loss=round(sum(losses[-20:]) / 20, 5),
                )
        model.eval()
        model.save_pretrained(out / f"epoch{epoch}", save_embedding_layers=False)
        with torch.inference_mode():
            probe = loss(torch, base, rows[:4], tok.pad_token_id).item()
        stats = measure(data, model, tok)
        item = dict(
            epoch=epoch,
            scores=stats,
            order=score(stats),
            probe=probe,
            loss=sum(losses) / len(losses),
            seconds=round(time.monotonic() - start, 1),
        )
        log("epoch", **item)
        history.append(item)
    best = max(history, key=lambda record: record["order"])
    summary = dict(
        base=data["base"],
        revision=data["revision"],
        seed=SEED,
        lr=lr,
        rows=len(rows),
        row_digest=digest,
        epochs=history,
        best=best["epoch"],
        peak_training_allocated_bytes=torch.cuda.max_memory_allocated(),
        packages=data["packages"],
    )
    (out / "fit.json").write_text(json.dumps(summary, indent=2))
    del opt, params
    orig = model.unload()
    if hasattr(orig, "peft_config"):
        del orig.peft_config
    selected = out / f"epoch{best['epoch']}"
    loaded = peft.PeftModel.from_pretrained(orig, selected).eval()
    with torch.inference_mode():
        reloaded = loss(
            torch, loaded.get_base_model(), rows[:4], tok.pad_token_id
        ).item()
    if abs(reloaded - best["probe"]) > 0.01:
        raise RuntimeError("Adapter reload mismatch")
    log("selected", epoch=best["epoch"], loss=best["probe"], reloaded=reloaded)
    merged = loaded.merge_and_unload(safe_merge=True)
    merged.config.use_cache = True
    merged.save_pretrained(out / "merged", max_shard_size="8GB")
    tok.padding_side = "right"
    tok.save_pretrained(out / "merged")
    log("merged", seconds=round(time.monotonic() - start, 1))


if __name__ == "__main__":
    main(ROOT / sys.argv[1])
