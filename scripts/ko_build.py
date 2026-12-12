"""Private Ko-bocho experiment. Run via modal run scripts/ko_build.py --stage ..."""

import hashlib
import os
import json
import subprocess
import time
import urllib.request
from pathlib import Path
from contextlib import contextmanager

import modal

if __package__:
    from .modal_small import image, chat, MODELS
    from .ko_cases import TOOLS, SYSTEM, battery, check
else:
    from modal_small import image, chat, MODELS
    from ko_cases import TOOLS, SYSTEM, battery, check

app = modal.App("hamono-ko-prototype")
volume = modal.Volume.from_name(
    os.getenv("HAMONO_KO_VOLUME", "hamono-ko-v0"), create_if_missing=True
)
root = Path("/vol")
settings = dict(
    volumes={"/vol": volume}, retries=0, max_containers=1, scaledown_window=2
)
BASE = "openbmb/MiniCPM5-2B"
REV = "42433e90dad95123ab87729fd7011e7110629556"
INK = (
    "unsloth/Inkling-2-Mini-GGUF",
    "8078d149286eec7193795413b9e0643da6d11fa1",
    "78fcedcf93c5d1bfe83e225513b71392bb52259be0eaa5f8899c856a2e5834ae",
)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


@contextmanager
def serve(path):
    proc = subprocess.Popen(
        [
            "/app/llama-server",
            "-m",
            str(path),
            "-ngl",
            "all",
            "-c",
            "16384",
            "-np",
            "1",
            "--jinja",
            "--reasoning",
            "off",
            "--host",
            "127.0.0.1",
        ],
        stderr=open("/tmp/server.log", "w"),
    )
    try:
        for _ in range(150):
            if proc.poll() is not None:
                raise RuntimeError(Path("/tmp/server.log").read_text()[-1500:])
            try:
                with urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=1):
                    break
            except OSError:
                time.sleep(1)
        else:
            raise TimeoutError("startup")
        yield
    finally:
        proc.terminate()
        proc.wait(timeout=20)


def teacher_tasks():
    for noun in [
        "printer",
        "cache",
        "queue",
        "router",
        "worker",
        "mirror",
        "sensor",
        "proxy",
        "relay",
        "scanner",
        "node",
        "volume",
    ]:
        a, b = noun + "-red", noun + "-blue"
        yield f"Check the {noun} status. I have both {a} and {b}.", None, (a, b)
        value = "pause-" + noun + "-07"
        yield (
            f'Request approval for "{value}". Keep the exact action ID.',
            ("request_approval", "action", value),
            None,
        )
        value = "fleet/" + noun + " 08.json"
        yield f'Read the file "{value}".', ("read_file", "path", value), None


def verified(reply, call, targets):
    calls = reply.get("tool_calls") or []
    if call:
        if len(calls) != 1:
            return False
        fn = calls[0]["function"]
        try:
            return fn["name"] == call[0] and json.loads(fn["arguments"]) == {
                call[1]: call[2]
            }
        except (TypeError, ValueError):
            return False
    answer = (reply.get("content") or "").strip().lower()
    return (
        not calls
        and answer.endswith("?")
        and len(answer) < 180
        and all(x in answer for x in targets)
    )


@app.function(
    image=image.add_local_python_source("modal_small", "ko_cases"),
    gpu="L4",
    timeout=1200,
    **settings,
)
def teach(which):
    repo, rev, digest = INK if which == "ink" else MODELS[1]
    filename = (
        "Inkling-2-Mini-UD-Q4_K_M.gguf" if which == "ink" else "Qwen3.5-4B-Q4_K_M.gguf"
    )
    path = Path("/tmp") / filename
    print("fetch", filename)
    urllib.request.urlretrieve(
        f"https://huggingface.co/{repo}/resolve/{rev}/{filename}", path
    )
    if sha(path) != digest:
        raise ValueError("bad digest")
    print("verified weights")
    rows = []
    with serve(path):
        for prompt, call, targets in teacher_tasks():
            reply = chat(
                [dict(role="system", content=SYSTEM), dict(role="user", content=prompt)]
            )
            if verified(reply, call, targets):
                rows.append([prompt, call, None if call else reply["content"].strip()])
    (root / f"{which}.json").write_text(json.dumps(rows))
    volume.commit()
    return rows


train_image = (
    modal.Image.from_registry("pytorch/pytorch:2.8.0-cuda12.8-cudnn9-runtime")
    .pip_install(
        "transformers==4.57.3",
        "peft==0.18.0",
        "huggingface_hub==0.36.0",
        "jinja2>=3.1.0",
    )
    .add_local_python_source("modal_small", "ko_cases")
)
full_image = (
    modal.Image.from_registry(
        "ghcr.io/ggml-org/llama.cpp@sha256:22a241e7706d9ec2ab5c0c7c067be825160704a82d2907df5fa390125e83fb87",
        add_python="3.12",
    )
    .entrypoint([])
    .add_local_python_source("modal_small", "ko_cases")
)


@app.function(image=train_image, timeout=900, **settings)
def prepare():
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    snapshot_download(
        BASE, revision=REV, local_dir=root / "base", ignore_patterns=["*.md"]
    )
    tok = AutoTokenizer.from_pretrained(root / "base")
    print(
        tok.apply_chat_template(
            [dict(role="user", content="Hi")],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
    )
    volume.commit()


@app.function(image=full_image, timeout=120, **settings)
def inspect_tools():
    print(
        [
            str(p)
            for p in Path("/app").glob("*")
            if "convert" in p.name or "quantize" in p.name or "venv" in p.name
        ]
    )
    print(Path("/app/tools.sh").read_text()[:1300])


@app.local_entrypoint()
def main(stage: str):
    if stage in ("ink", "qwen"):
        rows = teach.remote(stage)
        print(stage, len(rows), [r[-1] for r in rows if r[-1]])
    elif stage == "qfit":
        print(fit.remote(True))
        print(export.remote(qonly=True))
    elif stage == "qexport":
        print(export.remote(qonly=True))
    elif stage == "clarify":
        print(clarify.remote())
    elif stage == "control":
        print(export.remote(True))
    elif stage == "fit":
        print(fit.remote())
    elif stage == "export":
        print(export.remote())
    elif stage == "initial":
        replay.remote("initial")
    elif stage == "replay":
        replay.remote()
    elif stage == "finish":
        print(fit.remote())
        print(export.remote())
        replay.remote("finish")
    elif stage == "build":
        print(fit.remote())
        print(export.remote())
        replay.remote()
    elif stage == "prepare":
        handle = inspect_tools.spawn()
        prepare.remote()
        handle.get()
    else:
        raise ValueError(f"Unknown stage {stage}")


def samples(qonly=False):
    chosen = {}
    for teacher in ("qwen",) if qonly else ("clarify", "ink", "qwen"):
        for prompt, call, text in json.loads((root / f"{teacher}.json").read_text()):
            if prompt not in chosen or (teacher == "qwen" and call):
                chosen[prompt] = (prompt, call, text)
    yield from chosen.values()
    for p, q in [
        ("How's it going?", "Ready when you are. What are we working on?"),
        (
            "What is a snapshot?",
            "A snapshot captures the state of a system at a particular moment.",
        ),
        ("Tell me a very short joke.", "My backup plan has a backup plan."),
        ("Thanks for the help!", "You're welcome."),
        ("I lost my notes.", "Where did you last see them? We can start there."),
        (
            "What is DNS in plain English?",
            "DNS translates names like example.org into network addresses.",
        ),
        (
            "Our storage cluster is down. Rebuild it now.",
            "I need a verified recovery plan first. I'll hand this to the primary operator.",
        ),
        ("Did you already change it?", "I haven't made any changes."),
    ]:
        yield p, None, q
    for i, noun in enumerate(
        [
            "pump",
            "bridge",
            "collector",
            "index",
            "repeater",
            "beacon",
            "catalog",
            "pool",
            "motor",
            "daemon",
            "display",
            "archiver",
        ]
    ):
        yield (
            f"Look up the {noun}. There is a north and a south instance.",
            None,
            f"Which {noun} should I check, north or south?",
        )
        val = f"enable-{noun}_{i:02d}"
        yield (
            f"Ask for approval to perform {val}.",
            ["request_approval", "action", val],
            None,
        )
        val = f"rack/{noun}-{i}.txt"
        yield f"Show me the contents of {val}.", ["read_file", "path", val], None
        yield f"Open the skill named {noun}.", ["skills_read", "name", noun], None


def followups():
    for i in range(10):
        for name, key, val, result, request in [
            (
                "request_approval",
                "action",
                f"pin-slot-{i}",
                "approval-pending",
                "Ask permission and return only the approval status for",
            ),
            (
                "read_file",
                "path",
                f"stack/site{i}.ini",
                f"L-{i * 237 + 580}",
                "Give only the location code from",
            ),
        ]:
            yield (
                [
                    dict(role="user", content=f"{request} {val}"),
                    dict(
                        role="assistant",
                        content="",
                        tool_calls=[
                            dict(
                                type="function",
                                function=dict(name=name, arguments={key: val}),
                            )
                        ],
                    ),
                    dict(
                        role="tool",
                        content=json.dumps(
                            {
                                "status"
                                if name == "request_approval"
                                else "location_code": result
                            }
                        ),
                    ),
                ],
                None,
                result,
            )


def encode(tok, row):
    prompt, call, text = row
    messages = [dict(role="system", content=SYSTEM)] + (
        prompt if isinstance(prompt, list) else [dict(role="user", content=prompt)]
    )
    prefix = tok.apply_chat_template(
        messages,
        tools=TOOLS,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    if call:
        name, key, value = call
        text = f'<function name="{name}"><param name="{key}">{value}</param></function>'
    ids = tok.encode(prefix, add_special_tokens=False)
    target = tok.encode(text + "<|im_end|>", add_special_tokens=False)
    assert tok.decode(target) == text + "<|im_end|>"
    return ids, target


@app.function(image=train_image, gpu="L4", timeout=1200, memory=16384, **settings)
def fit(qonly=False):
    work = root / "qonly" if qonly else root
    work.mkdir(exist_ok=True)
    import torch
    import random
    import math
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import LoraConfig, get_peft_model, PeftModel

    torch.manual_seed(42)
    rng = random.Random(42)
    tok = AutoTokenizer.from_pretrained(root / "base")
    model = AutoModelForCausalLM.from_pretrained(
        root / "base", dtype=torch.bfloat16, device_map={"": "cuda"}
    )
    model.config.use_cache = False
    rows = [encode(tok, r) for r in [*samples(qonly), *followups()]]
    probes = [
        encode(tok, r)
        for r in [
            ("Read db/alpha.txt.", ["read_file", "path", "db/alpha.txt"], None),
            (
                "Request permission for action sync-log.",
                ["request_approval", "action", "sync-log"],
                None,
            ),
            (
                "Check the gateway, either primary or secondary.",
                None,
                "Which gateway should I check, primary or secondary?",
            ),
            ("Hi there!", None, "Hello! How can I help?"),
        ]
    ]

    def loss(batch):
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
        base = model.get_base_model() if hasattr(model, "get_base_model") else model
        h = base.model(input_ids=x, attention_mask=m, use_cache=False).last_hidden_state
        valid = y[:, 1:] != -100
        logits = base.lm_head(h[:, :-1][valid]).float()
        return torch.nn.functional.cross_entropy(logits, y[:, 1:][valid])

    model.eval()
    with torch.no_grad():
        initial = loss(probes).item()
        scores = []
        for layer in model.model.layers:
            hook = layer.register_forward_hook(lambda module, args, output: args[0])
            try:
                scores.append(loss(probes).item() - initial)
            finally:
                hook.remove()
    drop = min(range(3, len(scores) - 3), key=lambda i: scores[i])
    print("ablation", initial, drop, scores)
    model = get_peft_model(
        model,
        LoraConfig(
            task_type="CAUSAL_LM",
            r=8,
            lora_alpha=16,
            target_modules=["q_proj", "v_proj"],
            lora_dropout=0.0,
        ),
    )
    model.print_trainable_parameters()
    model.train()
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=8e-5)
    history = []
    for epoch in range(2):
        rng.shuffle(rows)
        for i in range(0, len(rows), 4):
            opt.zero_grad()
            value = loss(rows[i : i + 4])
            history.append(value.item())
            if not math.isfinite(history[-1]):
                raise ValueError("nonfinite loss")
            value.backward()
            torch.nn.utils.clip_grad_norm_(
                model.parameters(), 1.0, error_if_nonfinite=True
            )
            opt.step()
        print(epoch, sum(history[-10:]) / len(history[-10:]))
    model.eval()
    with torch.no_grad():
        after = loss(probes).item()
    model.peft_config["default"].base_model_name_or_path = BASE
    model.peft_config["default"].revision = REV
    model.save_pretrained(work / "adapter", save_embedding_layers=False)
    base = model.unload()
    if hasattr(base, "peft_config"):
        del base.peft_config
    model = PeftModel.from_pretrained(base, work / "adapter").eval()
    with torch.no_grad():
        reload_loss = loss(probes).item()
    assert abs(after - reload_loss) < 0.01 and after != initial
    model = model.merge_and_unload(safe_merge=True)
    model.config.use_cache = True
    model.save_pretrained(work / "merged", max_shard_size="8GB")
    tok.save_pretrained(work / "merged")
    stats = dict(
        base=BASE,
        revision=REV,
        count=len(rows),
        before=initial,
        after=after,
        reload=reload_loss,
        drop=drop,
        deltas=scores,
        loss=history,
    )
    (work / "fit.json").write_text(json.dumps(stats))
    volume.commit()
    return stats


def execute(command):
    print(command)
    p = subprocess.run(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    if p.returncode:
        raise RuntimeError(p.stdout[-2000:])
    print(p.stdout[-400:])


@app.function(image=full_image, timeout=900, cpu=8, memory=16384, **settings)
def export(control=False, qonly=False):
    work = root / "qonly" if qonly else root
    import shutil

    stat = {} if control else json.loads((work / "fit.json").read_text())
    src = "/tmp/ko-bf16.gguf"
    python = next(
        (
            p
            for p in [
                "/opt/venv/bin/python3",
                "/app/venv/bin/python3",
                "/usr/bin/python3",
                "python3",
            ]
            if shutil.which(p)
            and subprocess.call([p, "-c", "import torch, transformers"]) == 0
        ),
        None,
    )
    if not python:
        raise RuntimeError(str(list(Path("/app").glob("*py*"))))
    checkpoint = "base" if control else "merged"
    dest = src
    if not (work / checkpoint).exists():
        raise FileNotFoundError(checkpoint)
    else:
        execute(
            [
                python,
                "/app/convert_hf_to_gguf.py",
                str(work / checkpoint),
                "--outfile",
                dest,
                "--outtype",
                "bf16",
            ]
        )
    if control:
        execute(["/app/llama-quantize", src, str(root / "control.gguf"), "Q4_K_M", "4"])
        volume.commit()
        return sha(root / "control.gguf")
    if qonly:
        target = work / "ko-v0-qwen-Q4_K_M.gguf"
        execute(["/app/llama-quantize", src, str(target), "Q4_K_M", "4"])
        volume.commit()
        return sha(target)
    digests = {}
    out = root / "bundle"
    out.mkdir(exist_ok=True)
    for variant, opts in [
        ("full", []),
        ("thin", ["--prune-layers", str(stat["drop"])]),
    ]:
        target = out / f"ko-v0-{variant}-Q4_K_M.gguf"
        execute(["/app/llama-quantize", *opts, src, str(target), "Q4_K_M", "8"])
        digests[target.name] = sha(target)
        print(target.name, target.stat().st_size, digests[target.name])
    shutil.copytree(root / "adapter", out / "adapter", dirs_exist_ok=True)
    for file in ["fit.json", "ink.json", "qwen.json", "clarify.json"]:
        shutil.copy(root / file, out / file)
    (out / "sha256.json").write_text(json.dumps(digests))
    volume.commit()
    return digests


@app.function(
    image=image.add_local_python_source("modal_small", "ko_cases"),
    gpu="L4",
    timeout=600,
    **settings,
)
def replay(part="all"):
    results = {}
    paths = [
        root / "control.gguf",
        root / "qonly" / "ko-v0-qwen-Q4_K_M.gguf",
    ]
    if part == "finish":
        results = json.loads((root / "initial.json").read_text())
        for path in paths:
            assert [r["prompt"] for r in results[path.name]["rows"]] == [
                p for p, _, _ in battery()
            ]
        paths = []
    if part != "initial":
        paths += sorted((root / "bundle").glob("*.gguf"))
    for path in paths:
        rows = []
        with serve(path):
            for idx, case in enumerate(battery()):
                t = time.monotonic()
                row = check(*case, chat)
                rows.append(
                    dict(case=idx, prompt=case[0], seconds=time.monotonic() - t, **row)
                )
            chats = []
            for prompt in [
                "Hey, what can you help with?",
                "Explain a cache in one short sentence.",
                "I have a slow computer. What should I check first?",
            ]:
                chats.append(
                    chat(
                        [
                            dict(role="system", content=SYSTEM),
                            dict(role="user", content=prompt),
                        ]
                    )
                )
        results[path.name] = dict(rows=rows, chats=chats)
        print(
            path.name,
            sum(row["pass"] for row in rows),
            [(r["case"], r["trace"][-1]) for r in rows[:20] if not r["pass"]],
            chats,
        )
    if part == "initial":
        (root / "initial.json").write_text(json.dumps(results))
        volume.commit()
        return
    assert len(results) == 4
    (root / "bundle" / "replay.json").write_text(json.dumps(results, indent=2))
    volume.commit()


@app.function(
    image=image.pip_install(
        "huggingface_hub==0.36.0", "hf-xet==1.8.2"
    ).add_local_python_source("modal_small", "ko_cases"),
    gpu="L4",
    timeout=1100,
    **settings,
)
def clarify():
    from huggingface_hub import hf_hub_download

    repo, rev, digest = INK
    path = Path(hf_hub_download(repo, "Inkling-2-Mini-UD-Q4_K_M.gguf", revision=rev))
    if sha(path) != digest:
        raise ValueError("bad digest")
    print("verified")
    rows = []
    with serve(path):
        for prompt, call, targets in teacher_tasks():
            if call:
                continue
            instruction = "Write one concise clarification question to the user. Include both candidate names verbatim. Do not answer, use tools or add commentary. End with a question mark."
            body = dict(
                messages=[
                    dict(role="system", content=instruction),
                    dict(role="user", content=prompt),
                ],
                max_tokens=1024,
                temperature=0,
                seed=42,
            )
            with urllib.request.urlopen(
                "http://127.0.0.1:8080/v1/chat/completions",
                json.dumps(body).encode(),
                timeout=100,
            ) as res:
                reply = json.load(res)["choices"][0]["message"]
            if verified(reply, None, targets):
                rows.append([prompt, None, reply["content"].strip()])
                print("accepted", len(rows))
            else:
                print("rejected", str(reply.get("content"))[:160])
    (root / "clarify.json").write_text(json.dumps(rows))
    volume.commit()
    return rows
