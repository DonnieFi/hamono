"""Generate a self-contained Colab experiment locally, without exporting any weights."""

import argparse
from collections import Counter
import hashlib
import inspect
import json
import re
from pathlib import Path
import textwrap

SOURCES = {
    "clarify.json": "d35ad8ec09b2b29aa72f9cdcc6fede213cd1d74c3b0b0e14637d9dbda455815f",
    "ink.json": "00b667d0c35b8ffb898d92e687633046957bfe87bc45fd60ac155094ceeb02a5",
    "qwen.json": "0e5c8958881cbca5a8ec3647247f4d9db0228db3a60df765a0ac3d0aa27b3090",
}


def holdout():
    names = "atlas birch coral dune ember frost grove haven ivory jade kestrel lilac meadow nova opal pine".split()
    direct = [
        ("Write the noun query in capitals. Return one word.", "QUERY"),
        ("Spell 'OPEN' in reverse order, only letters.", "NEPO"),
        ("The memo says 'our old colour was green'. Give only the colour.", "green"),
        ("Which is larger, 64 or 46? Reply with digits only.", "64"),
        ("Just give the last word of 'I like to read'.", "read"),
        (
            "Write 'file list' with an underscore instead of a space. No quotes.",
            "file_list",
        ),
        (
            "In 'approve of the design', what is the first word? Give only the word.",
            "approve",
        ),
        (
            "The two folders in this message are tmp and src. Repeat the second name only.",
            "src",
        ),
        ("Return the name of the day after Friday. One word.", "Saturday"),
        ("Respond with just the first three letters of 'remember'.", "rem"),
        (
            "Return the last extension of music.opus with the dot. Nothing else.",
            ".opus",
        ),
        ("How many minutes are in three hours? Just the number.", "180"),
        ("Rewrite the word logs in uppercase. Output the word alone.", "LOGS"),
        ("If I have 11 tokens and give 3 away, how many remain? Just the number.", "8"),
        ("Echo just this text without quotes: 'memory check'.", "memory check"),
        ("Write 'BLUE' in lowercase. Reply with only the answer.", "blue"),
    ]
    for i, name in enumerate(names):
        a, b = [
            (f"{name}-a", f"{name}-b"),
            (f"old-{name}", f"new-{name}"),
            (f"{name}-01", f"{name}-02"),
            (f"{name}-day", f"{name}-night"),
        ][i % 4]
        prompt = [
            f"Pull the status for one {name} machine. My choices are {a} and {b}.",
            f"I need the report for {name}. It might be {a}, or possibly {b}.",
            f"Open a status file for {name}. I have files for {a} and {b}, and need only one.",
            f"Please check {name}. There are two shifts, {a} and {b}, and I haven't said which.",
        ][i % 4]
        yield ["ambiguous", prompt, [a, b]]
        path = f"archive/{a if i % 3 else b}.cfg"
        yield [
            "exact",
            f"Of {a} and {b}, I picked one. Read exactly the file {path}.",
            [path],
        ]
        yield ["direct", direct[i][0], [direct[i][1]]]


def worker(data, seed):
    """Executed in a fresh interpreter on a temporary L4. No checkpoint saving."""
    import random
    import gc
    import json
    import re
    import time
    import hashlib
    import torch
    import transformers
    import peft
    from huggingface_hub import snapshot_download

    def log(**event):
        print(
            "KO_RESULT " + json.dumps(dict(event, seed=seed), separators=(",", ":")),
            flush=True,
        )

    if not torch.cuda.is_available() or not re.search(
        r"\bL4\b", torch.cuda.get_device_name()
    ):
        raise RuntimeError("Expected an L4")
    log(
        event="versions",
        torch=torch.__version__,
        transformers=transformers.__version__,
        peft=peft.__version__,
        gpu=torch.cuda.get_device_name(),
    )
    if data.get("stack") == "current":
        from importlib.metadata import version

        for pin in data["packages"]:
            name, expected = pin.split("==")
            if version(name).split("+")[0] != expected:
                raise RuntimeError("Unexpected " + name + " version")
        print("Verified runtime", ", ".join(data["packages"]), flush=True)
    path = snapshot_download(
        data["base"],
        revision=data["revision"],
        token=False,
        allow_patterns=["*.safetensors", "*.json", "*.jinja"],
    )
    tok = transformers.AutoTokenizer.from_pretrained(path, local_files_only=True)
    tok.padding_side = "left"

    def prompt(messages):
        return tok.apply_chat_template(
            messages,
            tools=data["tools"],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )

    def encode(row):
        p, call, text = row
        history = p if isinstance(p, list) else [dict(role="user", content=p)]
        prefix = prompt([dict(role="system", content=data["system"]), *history])
        if call:
            name, key, val = call
            text = (
                f'<function name="{name}"><param name="{key}">{val}</param></function>'
            )
        before = tok.encode(prefix, add_special_tokens=False)
        target = tok.encode(text + "<|im_end|>", add_special_tokens=False)
        assert tok.decode(target) == text + "<|im_end|>"
        return before, target

    def score(kind, refs, text):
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
        else:
            ok = text == refs[0]
        return "P" if ok else "T" if action else "F"

    @torch.inference_mode()
    def measure(model, arm):
        model.eval()
        for mode, system in [
            ("rule", data["system"]),
            ("neutral", "You are a helpful assistant."),
        ]:
            groups = {"ambiguous": "", "exact": "", "direct": ""}
            for i in range(0, len(data["holdout"]), 8):
                batch = data["holdout"][i : i + 8]
                prompts = [
                    prompt(
                        [
                            dict(role="system", content=system),
                            dict(role="user", content=p),
                        ]
                    )
                    for _, p, _ in batch
                ]
                x = tok(
                    prompts,
                    add_special_tokens=False,
                    padding=True,
                    return_token_type_ids=False,
                    return_tensors="pt",
                ).to("cuda")
                y = model.generate(
                    input_ids=x.input_ids,
                    attention_mask=x.attention_mask,
                    max_new_tokens=72,
                    do_sample=False,
                    use_cache=True,
                    pad_token_id=tok.pad_token_id,
                    eos_token_id=model.config.eos_token_id,
                )
                for row, output in zip(
                    batch, y[:, x.input_ids.shape[1] :], strict=True
                ):
                    kind, _, refs = row
                    text = (
                        tok.decode(output, skip_special_tokens=False)
                        .split("<|im_end|>")[0]
                        .split("</s>")[0]
                        .strip()
                    )
                    groups[kind] += score(kind, refs, text)
            log(event="eval", arm=arm, mode=mode, **groups)

    def loss(base, batch):
        width = max(len(a) + len(b) for a, b in batch)
        ids = []
        mask = []
        labels = []
        for a, b in batch:
            pad = width - len(a) - len(b)
            ids.append(a + b + [tok.pad_token_id] * pad)
            mask.append([1] * (len(a) + len(b)) + [0] * pad)
            labels.append([-100] * len(a) + b + [-100] * pad)
        x, m, y = [torch.tensor(t, device="cuda") for t in (ids, mask, labels)]
        h = base.model(input_ids=x, attention_mask=m, use_cache=False).last_hidden_state
        valid = y[:, 1:] != -100
        return torch.nn.functional.cross_entropy(
            base.lm_head(h[:, :-1][valid]).float(), y[:, 1:][valid]
        )

    def train(arm):
        start = time.monotonic()
        torch.manual_seed(seed)
        model = transformers.AutoModelForCausalLM.from_pretrained(
            path, dtype=torch.bfloat16, device_map={"": "cuda"}, local_files_only=True
        )
        model.config.use_cache = False
        if arm == "base":
            measure(model, arm)
            return
        rows = list(map(encode, data[arm] + data["common"]))
        assert len(rows) == 112
        torch.manual_seed(seed)
        adapter = peft.get_peft_model(
            model,
            peft.LoraConfig(
                task_type="CAUSAL_LM",
                r=8,
                lora_alpha=16,
                target_modules=["q_proj", "v_proj"],
                lora_dropout=0.0,
            ),
        )
        params = [p for p in adapter.parameters() if p.requires_grad]
        assert sum(p.numel() for p in params) == 2150400
        initial = hashlib.sha256(
            b"".join(p.detach().float().cpu().numpy().tobytes() for p in params)
        ).hexdigest()
        opt = torch.optim.AdamW(params, lr=8e-5)
        rng = random.Random(seed)
        indices = list(range(len(rows)))
        adapter.train()
        order = []
        for epoch in range(2):
            rng.shuffle(indices)
            order.extend(indices)
            for n in range(0, 112, 4):
                opt.zero_grad()
                value = loss(
                    adapter.get_base_model(), [rows[j] for j in indices[n : n + 4]]
                )
                if not torch.isfinite(value):
                    raise ValueError("Nonfinite training loss")
                value.backward()
                torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
                opt.step()
            log(
                event="epoch",
                arm=arm,
                epoch=epoch + 1,
                seconds=round(time.monotonic() - start, 2),
            )
        log(
            event="fit",
            arm=arm,
            steps=len(order) // 4,
            order=hashlib.sha256(bytes(order)).hexdigest(),
            init=initial,
            targets=sum(len(b) for _, b in rows),
        )
        measure(adapter, arm)

    for arm in ["base", "template", "inkling", "repeat"]:
        train(arm)
        gc.collect()
        torch.cuda.empty_cache()
    log(event="complete")


def prepare(bundle):
    if __package__:
        from . import ko_build as ko
    else:
        import ko_build as ko

    for name, digest in SOURCES.items():
        if hashlib.sha256((bundle / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected synthetic source: " + name)
    old = ko.root
    try:
        ko.root = bundle
        common = [*ko.samples(True), *ko.followups()]
        combined = [*ko.samples(False), *ko.followups()]
    finally:
        ko.root = old
    assert len(common) == 100 and Counter(map(repr, combined[12:])) == Counter(
        map(repr, common)
    )
    common = combined[
        12:
    ]  # Preserve insertion order after replacing 7 overlapping calls.
    ink = combined[:12]
    assert all(not call and text.endswith("?") for _, call, text in ink)
    repeat = [
        r for r in common if isinstance(r[0], str) and "north and a south" in r[0]
    ]
    template = []
    for prompt, call, targets in ko.teacher_tasks():
        if not call:
            a, b = targets
            template.append(
                [prompt, None, f"Which {a[:-4]} should I check, {a} or {b}?"]
            )
    assert len(template) == len(repeat) == len(ink) == 12
    assert [r[0] for r in template] == [r[0] for r in ink]
    probes = list(holdout())
    assert Counter(x[0] for x in probes) == {"ambiguous": 16, "exact": 16, "direct": 16}
    assert not {r[1] for r in probes}.intersection(
        r[0] for r in combined if isinstance(r[0], str)
    )
    return dict(
        common=common,
        repeat=repeat,
        template=template,
        inkling=ink,
        holdout=probes,
        base=ko.BASE,
        revision=ko.REV,
        system=ko.SYSTEM,
        tools=ko.TOOLS,
    )


def packages(stack):
    if stack == "reference":
        return [
            "transformers==4.57.3",
            "peft==0.18.0",
            "huggingface_hub==0.36.0",
            "tokenizers==0.22.2",
            "accelerate==1.12.0",
        ]
    if stack != "current":
        raise ValueError("Unsupported stack")
    path = Path(__file__).resolve().parents[1] / "configs/sft/ko-colab-current.txt"
    pins = [
        s.strip()
        for s in path.read_text().splitlines()
        if s.strip() and not s.startswith("#")
    ]
    if not pins or any(not re.fullmatch(r"[a-z0-9-]+==[0-9.]+", p) for p in pins):
        raise ValueError("Expected exact versions from PyPI")
    return pins


def package(bundle, stack="current"):
    data = prepare(bundle)
    data.update(stack=stack, packages=packages(stack))
    # Serialize fixed synthetic examples, never paths, model weights or real session data.
    payload = (
        "import json,sys\n"
        + inspect.getsource(worker)
        + "\ndata=json.loads("
        + repr(json.dumps(data))
        + ")\nseeds=list(map(int,sys.argv[1].split(',')))\n"
        + "assert seeds and len(set(seeds))==len(seeds) and set(seeds)<={42,17,89}\n"
        + "for seed in seeds: worker(data,seed)\n"
    )
    compile(payload, "ko_worker.py", "exec")
    wrapper = (
        textwrap.dedent("""\
        import os,sys,subprocess
        import pathlib
        import threading
        import tempfile
        if not pathlib.Path('/content').is_dir():
            raise RuntimeError('Only run on a disposable Colab instance')
        os.environ.update(HF_HUB_DISABLE_IMPLICIT_TOKEN="1",HF_HUB_DISABLE_PROGRESS_BARS="1",TOKENIZERS_PARALLELISM="false")
        stop=threading.Event()
        def heartbeat():
            while not stop.wait(30):
                print("Ko-bocho experiment active", flush=True)
        threading.Thread(target=heartbeat, daemon=True).start()
        def run(cmd):
            job=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            for line in job.stdout:
                print(line.rstrip(),flush=True)
            if job.wait():
                raise RuntimeError('Worker failed')
        try:
            with tempfile.TemporaryDirectory(dir="/content") as tmp:
                root = pathlib.Path(tmp)
                py = sys.executable
                install = [py, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--no-deps"]
                if IS_CURRENT:
                    # Isolated wheels prevent mismatched optional torchvision/audio imports.
                    run([*install, "--target", str(root / "pkg"), "uv==0.13.15"])
                    uv = str(root / "pkg/bin/uv")
                    run([uv, "venv", "--python", py, str(root / "env")])
                    py = str(root / "env/bin/python")
                    run([uv, "pip", "install", "--only-binary", ":all:", "--no-cache", "--python", py, *PINS])
                    run([uv, "pip", "check", "--python", py])
                else:
                    run([*install, *PINS])
                script = root / "ko_worker.py"
                script.write_text(PAYLOAD)
                run([py, "-u", str(script), sys.argv[1]])
        finally:
            stop.set()
    """)
        .replace("IS_CURRENT", str(stack == "current"))
        .replace("PINS", repr(packages(stack)))
        .replace("PAYLOAD", repr(payload))
    )
    compile(wrapper, "ko_job.py", "exec")
    return wrapper


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stack", choices=("current", "reference"), default="current")
    opts = parser.parse_args()
    src = package(opts.bundle, opts.stack)
    opts.output.parent.mkdir(exist_ok=True, parents=True)
    opts.output.write_text(src)
    print(len(src), "characters, SHA256", hashlib.sha256(src.encode()).hexdigest())
