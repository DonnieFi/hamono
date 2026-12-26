"""Generate docs/overview.html from .beads/issues.jsonl in the parchment/ink board style."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISSUES_PATH = ROOT / ".beads" / "issues.jsonl"
OUT_PATH = ROOT / "docs" / "overview.html"

COLUMNS = [
    {
        "id": "evidence",
        "kicker": "Phase 1",
        "name": "Evidence & baseline",
        "when": "Collaborator trial + 3060 Gate 1",
        "accent": "#d9772c",
    },
    {
        "id": "data",
        "kicker": "Phase 2",
        "name": "Smoke & dataset",
        "when": "Colab check + 1.5k-1.8k rows",
        "accent": "#b45309",
    },
    {
        "id": "petty",
        "kicker": "Phase 3",
        "name": "#1 Petty (9B)",
        "when": "RTX 3060 12 GB text-only",
        "accent": "#9a3412",
    },
    {
        "id": "tiers",
        "kicker": "Phase 4",
        "name": "#2 Ko-bocho & #3 Gyuto",
        "when": "3B low-autonomy -> 12B+ vision",
        "accent": "#4d6b57",
    },
    {
        "id": "later",
        "kicker": "Deferred / v2",
        "name": "Lab & optional HF",
        "when": "After Petty v1 proves out",
        "accent": "#6f645a",
    },
]

COLUMN_OF = {
    "zuf": "evidence",
    "xnu": "petty",
    "zw7": "petty",
    "gb0": "tiers",
    "p91": "tiers",
    "6yi": "petty",
    "afh": "petty",
    "93x": "petty",
    "yrw": "petty",
    "mf2": "petty",
    "6uf": "petty",
    "qjk": "petty",
    "an0": "petty",
    "fso": "evidence",
    "s0e": "petty",
    "vl2": "tiers",
    "g2a.2": "evidence",
    "q7j": "evidence",
    "g2a.3": "data",
    "g2a.1": "data",
    "3ym": "data",
    "cmr": "petty",
    "y0j": "petty",
    "80v": "tiers",
    "80v.1": "tiers",
    "80v.2": "tiers",
    "80v.3": "tiers",
    "80v.4": "tiers",
    "80v.5": "tiers",
    "80v.6": "tiers",
    "80v.7": "tiers",
    "80v.8": "tiers",
    "176": "later",
    "5tb": "later",
    "9fg": "later",
    "fs2": "later",
}

FOOT_OF = {
    "zuf": "No GPU · 12 synthetic prompt pairs",
    "xnu": "Authorized tester · earlier e136 check",
    "zw7": "Authorized tester · one 99/24 file at four settings",
    "p91": "No GPU · missing, stale and conflicting evidence",
    "gb0": "16 GB desktop · public model · full offload",
    "6yi": "Private GGUF · launcher and verification",
    "afh": "e136 · projected Qwen and Inkling weights",
    "93x": "Petty e96 · 9.56B total · 2.50B active",
    "yrw": "Local backup · 24 simulated agent tasks",
    "mf2": "Stored and active experts · matched prompts",
    "6uf": "Blind reply review · local SQLite",
    "qjk": "Four teachers · one student and controls",
    "an0": "Dataset audit · repeats and permissions",
    "fso": "Prompt comparisons · synthetic panels",
    "s0e": "136 and 96 routed experts · 16 active",
    "vl2": "Gyuto · reserve e136 and defer larger studies",
    "g2a": "9B -> 3B -> 12B+ · 7 v1 tasks · starts with g2a.2",
    "g2a.2": "Synthetic checks passed · private field reports pending",
    "q7j": "50 cross-OS prompts · MiniCPM5 vs Qwen3.5-9B",
    "g2a.3": "Open-in-Colab notebook · runtime.unassign() · PR CI",
    "g2a.1": "~500 rows · compat_model_code · --no-load-in-4bit",
    "3ym": "38/52/10 split · 40/30/30 harness split · private",
    "cmr": "REAP 160->96 experts (if Gate 1) · QLoRA r=16 · imatrix",
    "y0j": "3-run paired 95% CI · --top-k 1 · optional lm_head edit",
    "80v": "3B text-only (<think> off) -> 12B+ optional Vision",
    "80v.1": "Mixed precision · adapter save/reload",
    "80v.2": "Hamono SFT vs post-trained Inkling",
    "80v.3": "16–24 GB serving · 10 GiB stretch goal",
    "80v.4": "Start here · synthetic tools on CPU",
    "80v.5": "Check labels and reserve unseen task families",
    "80v.6": "Parallel start · compare token IDs on CPU",
    "80v.7": "Fixed scenarios · existing candidates only",
    "80v.8": "Hold or request approval · no training",
    "176": "Deferred · revisit after Petty v1",
    "5tb": "Waits on lab runtime choice (176)",
    "9fg": "Waits on full lab runner (5tb)",
    "fs2": "Deferred · uncommitted until sanitization proven",
}

LANDED = [
    {
        "name": "Ko-bocho prototype",
        "line": "Private v6 scored 43/48 on synthetic tasks against 30/48 for MiniCPM5 at the same size. Direct answers still need work. Petty gates remain open.",
        "ids": ["scl", "z22", "vzg", "wvn", "juc", "8ln", "n1l"],
    },
    {
        "name": "Repo & rules",
        "line": "Post-training layout (configs/, data/, evals/, lab/, pipelines/, recipes/), secret .gitignore, main force-push blocked.",
        "ids": [],
    },
    {
        "name": "Base & runtime",
        "line": "MiniCPM5-15B-A2.5B-SFT and Qwen3.5-9B are the Petty v1 bake-off candidates; MiniCPM5 was a late entry. Verified vendor/llama.cpp (b12991) minicpm5_moe support.",
        "ids": ["944"],
    },
    {
        "name": "Harness co-design",
        "line": "Mapped OpenClaw full/minimal prompts, approval-pending gating, SOUL.md/SKILL.md boundaries, and three tiers of context.",
        "ids": ["g4c"],
    },
    {
        "name": "Dataset audit & gate",
        "line": "Verified public harness dataset manifest with licenses/filters, plus the Petty Go/No-Go brief: serving first, then SFT/ORPO only for behavioral failures.",
        "ids": [],
    },
    {
        "name": "Scope & lineup",
        "line": "OS-agnostic (Linux/macOS/Windows), Tailscale/WireGuard + API/MCP core, 9B -> 3B -> 12B+ order, Hamono craftsperson voice.",
        "ids": [],
    },
]

FEATURES = [
    {
        "name": "Ko-bocho: before training",
        "line": "Start with 80v.4 and 80v.6. Review examples and compare existing candidates before deciding whether to request a pilot.",
        "ids": ["80v.4", "80v.6", "80v.5", "80v.7", "80v.8"],
    },
    {
        "name": "Help test Petty and Gyuto",
        "line": "Start with zuf or p91 if you have no GPU. Try zw7 for Petty 99/24, xnu for the earlier preview or gb0 for a 16 GB desktop. Share counts only.",
        "ids": ["zuf", "p91", "zw7", "xnu", "gb0"],
    },
    {
        "name": "Model experiments",
        "line": "Petty 99/24 stores 9.82B parameters and uses about 3.18B per token. Compare with 96/24. The earlier 12.96B preview is a Gyuto reference.",
        "ids": ["mf2", "qjk", "an0", "6uf", "yrw", "93x", "fso", "s0e", "6yi", "vl2", "afh"],
    },
    {
        "name": "Evidence & baselines",
        "line": "Opt-in local scrubber + 3-collaborator trial, then 50-prompt cross-OS eval & 3060 baseline.",
        "ids": ["g2a.2", "q7j"],
    },
    {
        "name": "Smoke & dataset",
        "line": "Open-in-Colab launcher + PR preflight CI, 500-row smoke test, curated public-source manifest, and ~1.5k-1.8k curated cross-OS rows.",
        "ids": ["g2a.3", "g2a.1", "3ym"],
    },
    {
        "name": "#1 Petty (9B, 3060)",
        "line": "REAP 40% prune (if Gate 1 needs headroom) + QLoRA healing + imatrix Q4_K_M + paired-CI benchmark.",
        "ids": ["cmr", "y0j"],
    },
    {
        "name": "v2 blades & deferred",
        "line": "#2 Ko-bocho (3B low-autonomy), #3 Gyuto (12B+ optional Vision), full lab, and optional HF release.",
        "ids": ["80v", "80v.1", "80v.2", "80v.3", "176", "5tb", "9fg", "fs2"],
    },
]


def short_id(full_id: str) -> str:
    return full_id.removeprefix("hamono-")


def load_beads() -> list[dict]:
    raw_items = [
        json.loads(line)
        for line in ISSUES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_id = {item["id"]: item for item in raw_items}
    out = []
    for item in raw_items:
        # Gates are process metadata, not workstream cards; the graph shows the
        # work they block instead.
        if item.get("issue_type") == "gate":
            continue
        sid = short_id(item["id"])
        parent = ""
        blockers = []
        for dep in item.get("dependencies", []):
            dep_id = dep.get("depends_on_id", "")
            dep_type = dep.get("type", "")
            if dep_type == "parent-child":
                parent = short_id(dep_id)
            elif dep_type == "blocks":
                target = by_id.get(dep_id)
                if target and target.get("status") != "closed" and target.get("issue_type") != "gate":
                    blockers.append(short_id(dep_id))
        status = item.get("status", "open")
        # An assigned field trial can remain open while evidence is pending.
        available = status == "open" and not blockers and item.get("issue_type") != "epic"
        assigned = available and bool(item.get("assignee"))
        claimable = available and not assigned
        stand = item.get("close_reason", "") if status == "closed" else ""
        if not stand:
            if status == "deferred":
                stand = item.get("notes") or "Deferred until v1 Petty finishes."
            elif assigned:
                stand = "Already assigned. " + FOOT_OF.get(sid, "Check the notes for progress.")
            elif claimable:
                stand = "Ready to claim. Choose a task that fits your setup."
            elif status == "in_progress":
                stand = "Claimed. Work is in progress."
            elif status == "open" and item.get("issue_type") == "epic":
                stand = "Active v1 Epic (9B Petty -> 3B Ko-bocho -> 12B+ Gyuto). Starts with g2a.2."
            else:
                stand = "Waiting on " + ", ".join(blockers) + "."
        out.append(
            {
                "id": item["id"],
                "short": sid,
                "title": item.get("title", ""),
                "status": status,
                "assigned": assigned,
                "claimable": claimable,
                "priority": item.get("priority", 2),
                "type": item.get("issue_type", "task"),
                "parent": parent,
                "blockers": blockers,
                "labels": item.get("labels", []),
                "description": item.get("description", ""),
                "acceptance": item.get("acceptance_criteria") or item.get("acceptance", ""),
                "notes": item.get("notes", ""),
                "stand": stand,
                "foot": FOOT_OF.get(sid, ""),
            }
        )
    return out


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hamono plan</title>
<style>
  :root {{
    --paper: #f4efe6;
    --ink: #241c16;
    --muted: #6f645a;
    --line: #e4d9c8;
    --card: #fffaf3;
    --amber: #d9772c;
    --amber-soft: #f4e2cc;
    --hot: #9a3412;
    --done: #24543a;
    --done-soft: #e5f0e8;
    --defer: #7b6f64;
    --defer-soft: #ece6dc;
    --shadow: 0 10px 30px rgba(48, 32, 16, 0.08);
    --serif: "Iowan Old Style", Palatino, "Palatino Linotype", Georgia, serif;
    --sans: "Avenir Next", "Segoe UI", sans-serif;
    --mono: "IBM Plex Mono", ui-monospace, "SFMono-Regular", Menlo, monospace;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; }}
  body {{
    min-height: 100vh;
    color: var(--ink);
    font-family: var(--sans);
    background:
      radial-gradient(1200px 500px at 10% -10%, #fff 0%, transparent 55%),
      linear-gradient(180deg, #f7f1e7 0%, var(--paper) 240px);
  }}
  body::before {{
    content: "";
    pointer-events: none;
    position: fixed;
    inset: 0;
    background-image: radial-gradient(rgba(36, 28, 22, 0.04) 0.6px, transparent 0.6px);
    background-size: 22px 22px;
  }}
  header, main {{ position: relative; }}
  header {{
    padding: 28px 28px 8px;
    display: grid;
    grid-template-columns: 1fr minmax(220px, 320px);
    gap: 18px 28px;
    align-items: end;
  }}
  h1 {{
    font-family: var(--serif);
    font-weight: 500;
    font-size: clamp(40px, 5vw, 64px);
    letter-spacing: -0.03em;
    line-height: 0.95;
    margin: 0;
  }}
  h1 span {{ color: var(--amber); }}
  .lede {{ max-width: 76ch; margin: 10px 0 0; color: var(--muted); font-size: 16px; line-height: 1.45; }}
  .lede a {{ color: var(--hot); text-underline-offset: 3px; }}
  .lede a:focus-visible {{ outline: 2px solid var(--hot); outline-offset: 3px; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }}
  .legend span {{
    font: 12px var(--mono);
    border-radius: 999px;
    padding: 4px 10px;
    border: 1px solid var(--line);
    background: var(--card);
  }}
  .legend .is-done {{ background: var(--done-soft); color: var(--done); border-color: #c5d9cc; }}
  .legend .is-next {{ background: var(--amber-soft); color: var(--hot); border-color: #e7c39a; }}
  .legend .is-wait {{ color: var(--muted); }}
  .legend .is-defer {{ background: var(--defer-soft); color: var(--defer); border-color: #d6cdc0; }}
  .search {{
    justify-self: end;
    width: 100%;
    border: 1px solid var(--line);
    background: var(--card);
    border-radius: 999px;
    padding: 12px 16px;
    font: 15px var(--sans);
    color: var(--ink);
    box-shadow: var(--shadow);
  }}
  .search:focus {{ outline: 2px solid var(--amber); border-color: transparent; }}
  .band {{ padding: 6px 28px 0; }}
  .band h2 {{
    font: 11px var(--mono);
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--amber);
    margin: 12px 0 0;
  }}
  .band.done h2 {{ color: var(--done); }}
  .shelf {{
    display: grid;
    grid-template-columns: repeat(4, minmax(180px, 1fr));
    gap: 12px;
    padding: 10px 28px 4px;
  }}
  .feature {{
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 14px 14px 12px;
    box-shadow: var(--shadow);
    min-width: 0;
  }}
  .feature.is-done {{ background: #f3f7f4; border-color: #c5d9cc; }}
  .feature h2 {{
    font-family: var(--serif);
    font-size: 20px;
    font-weight: 500;
    margin: 0 0 4px;
    letter-spacing: -0.02em;
  }}
  .feature.is-done h2 {{ color: var(--done); }}
  .feature p {{ margin: 0 0 10px; color: var(--muted); font-size: 13px; line-height: 1.35; }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .chip, .bead {{
    font: 12px/1.2 var(--mono);
    border: 1px solid var(--line);
    background: #fff;
    color: var(--ink);
    border-radius: 999px;
    padding: 4px 8px;
    cursor: pointer;
  }}
  .chip:hover, .chip:focus, .chip.is-hot {{ background: var(--amber-soft); border-color: #e7c39a; }}
  .chip.is-next {{ background: var(--amber-soft); color: var(--hot); border-color: #e7c39a; }}
  .chip.is-done {{ background: var(--done-soft); color: var(--done); border-color: #c5d9cc; }}
  .chip.is-defer {{ background: var(--defer-soft); color: var(--defer); border-color: #d6cdc0; }}
  .workspace {{
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 0;
    align-items: start;
    padding: 8px 12px 40px 0;
  }}
  .flow-scroll {{ min-width: 0; overflow: auto; padding: 12px 12px 28px 28px; }}
  .flow {{ position: relative; }}
  .columns {{ display: flex; gap: 22px; position: relative; z-index: 1; }}
  .column {{ width: 248px; flex: none; }}
  .column header {{
    display: block;
    padding: 0 0 10px;
    position: sticky;
    top: 0;
    background: linear-gradient(var(--paper), rgba(244, 239, 230, 0.94) 72%, transparent);
    z-index: 2;
  }}
  .kicker {{
    font: 11px var(--mono);
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--amber);
  }}
  .column h3 {{
    font-family: var(--serif);
    font-size: 22px;
    font-weight: 500;
    margin: 2px 0;
    letter-spacing: -0.02em;
  }}
  .when {{ color: var(--muted); font-size: 12px; line-height: 1.35; min-height: 32px; }}
  .stack {{ display: flex; flex-direction: column; gap: 12px; }}
  .bead {{
    display: block;
    width: 100%;
    text-align: left;
    border-radius: 14px;
    padding: 9px 11px 10px;
    background: var(--card);
    box-shadow: 0 1px 0 rgba(255,255,255,0.8) inset;
    border-left-width: 4px;
  }}
  .bead .id {{ display: flex; justify-content: space-between; gap: 8px; color: var(--muted); }}
  .bead .name {{
    display: block;
    margin-top: 4px;
    font-family: var(--serif);
    font-size: 14.5px;
    line-height: 1.25;
    letter-spacing: -0.01em;
  }}
  .bead .foot {{ display: block; margin-top: 6px; font: 11.5px/1.35 var(--sans); color: var(--muted); }}
  .bead.is-wait {{ background: var(--card); }}
  .bead.is-defer {{ background: #f3eee6; opacity: 0.85; }}
  .bead.is-next {{
    background: color-mix(in srgb, var(--amber) 14%, #fff);
    box-shadow: 0 0 0 2px var(--amber), 0 4px 12px rgba(36,28,22,0.12);
  }}
  .bead.is-next .id, .bead.is-next .foot {{ color: var(--hot); font-weight: 650; }}
  .bead.is-next .id {{ font-weight: 700; }}
  .bead.is-hot {{ border-color: var(--hot); background: #fff7ed; box-shadow: 0 0 0 2px #fdba74; }}
  .flow.has-focus .bead:not(.is-near) {{ opacity: 0.35; }}
  .bead.is-dim, .chip.is-dim {{ opacity: 0.2; }}
  svg.edges {{ position: absolute; inset: 0; width: 100%; height: 100%; z-index: 0; overflow: visible; pointer-events: none; }}
  svg.edges path {{ fill: none; stroke: #c4b49a; stroke-width: 1.6; }}
  svg.edges path.is-back {{ stroke: #b4483a; stroke-dasharray: 4 4; }}
  svg.edges path.is-hot {{ stroke: var(--hot); stroke-width: 2.4; }}
  .flow.has-focus svg.edges path:not(.is-hot) {{ opacity: 0.15; }}
  .dock {{
    position: fixed;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: min(820px, calc(100vw - 28px));
    max-height: min(86vh, 920px);
    overflow: auto;
    overflow-wrap: anywhere;
    z-index: 60;
    margin: 0;
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 20px;
    box-shadow: 0 24px 70px rgba(40, 32, 24, 0.3), 0 2px 8px rgba(40, 32, 24, 0.12);
    padding: 24px 28px 28px;
    overscroll-behavior: contain;
  }}
  .dock:empty {{ display: none; }}
  .scrim {{
    position: fixed;
    inset: 0;
    z-index: 55;
    background: rgba(32, 27, 22, 0.42);
    backdrop-filter: blur(2px);
  }}
  .scrim[hidden], .dock[hidden] {{ display: none; }}
  .dock .close {{
    position: absolute;
    top: 10px;
    right: 12px;
    width: 42px;
    height: 42px;
    border-radius: 50%;
    border: 1px solid var(--line);
    background: var(--paper);
    color: var(--muted);
    font: 16px/1 var(--sans);
    cursor: pointer;
  }}
  .dock .close:hover, .dock .close:focus {{ color: var(--ink); border-color: var(--muted); }}
  .dock .eyebrow {{ font: 12px var(--mono); color: var(--amber); margin: 0; }}
  .dock h2 {{ padding-right: 32px; font-family: var(--serif); font-weight: 500; font-size: 28px; letter-spacing: -0.03em; line-height: 1.1; margin: 6px 0 8px; }}
  .meta {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }}
  .pill {{ font-size: 12px; border-radius: 999px; padding: 3px 8px; background: var(--amber-soft); font-family: var(--mono); }}
  .pill.is-done {{ background: var(--done-soft); color: var(--done); }}
  .pill.is-next {{ background: var(--amber-soft); color: var(--hot); }}
  .pill.is-wait {{ background: #efeae2; color: var(--muted); }}
  .pill.is-defer {{ background: var(--defer-soft); color: var(--defer); }}
  .dock h3 {{ font-size: 11px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); margin: 14px 0 4px; }}
  .dock p, .dock li {{ font-size: 14px; line-height: 1.45; white-space: pre-wrap; }}
  .dock ul {{ margin: 0; padding-left: 18px; }}
  .dock button.link {{
    display: block;
    width: 100%;
    text-align: left;
    border: 0;
    background: transparent;
    padding: 2px 0;
    font: 13px var(--sans);
    color: var(--ink);
    cursor: pointer;
  }}
  .dock button.link:hover {{ color: var(--hot); }}
  @media (max-width: 1100px) {{
    header {{ grid-template-columns: 1fr; }}
    .search {{ justify-self: start; max-width: 420px; }}
    .shelf {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    .dock {{ width: calc(100vw - 20px); padding: 20px 18px 22px; max-height: 88vh; }}
  }}
  @media (max-width: 620px) {{
    body > header {{ padding: 20px 16px 8px; }}
    .shelf {{ grid-template-columns: 1fr; padding-inline: 16px; }}
    .legend span {{ white-space: normal; }}
    .lede {{ line-height: 1.6; }}
  }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Hamono <span>plan</span></h1>
    <p class="lede">Pick an amber task to help test <strong>Ko-bocho, Petty or Gyuto</strong>. Open a card to see what you need and how to claim it. Arrows lead from a blocker to the task it frees. Snapshot {snapshot}.</p>
    <p class="lede"><a href="https://hamono-readme.static.hf.space/review.html">Try four recorded examples</a> · <a href="https://huggingface.co/hamono">Meet the models</a></p>
    <div class="legend">
      <span class="is-done">complete &middot; closed bead or landed foundation</span>
      <span class="is-next">next &middot; available to claim</span>
      <span class="is-wait">waiting &middot; blocked by earlier work</span>
      <span class="is-defer">deferred &middot; v2 / uncommitted</span>
      <span class="is-wait">&rarr; finish first frees the next</span>
    </div>
  </div>
  <input class="search" type="search" placeholder="Filter beads" aria-label="Filter beads">
</header>
<div class="band done"><h2>Already in place</h2></div>
<div class="shelf" id="landed"></div>
<div class="band"><h2>Workstreams</h2></div>
<div class="shelf" id="shelf"></div>
<div class="workspace">
  <div class="flow-scroll">
    <div class="flow" id="flow">
      <svg class="edges" id="edges"></svg>
      <div class="columns" id="columns"></div>
    </div>
  </div>
  <div class="scrim" id="scrim" hidden></div>
  <aside class="dock" id="dock" aria-live="polite" hidden></aside>
</div>
<script>
const DATA = {data_json};
const COLUMNS = {columns_json};
const COLUMN_OF = {column_of_json};
const NEXT = new Set({next_json});

const byShort = Object.fromEntries(DATA.beads.map((b) => [b.short, b]));
for (const b of DATA.beads) b.column = COLUMN_OF[b.short] || "";
const dependents = {{}};
for (const b of DATA.beads) {{
  for (const blocker of b.blockers) (dependents[blocker] ||= []).push(b.short);
}}
const rankMemo = {{}};
function rank(short, trail) {{
  if (rankMemo[short] != null) return rankMemo[short];
  if (trail.has(short)) return 0;
  trail.add(short);
  const b = byShort[short];
  let v = 0;
  for (const blocker of (b?.blockers || [])) {{
    if (byShort[blocker]) v = Math.max(v, rank(blocker, trail) + 1);
  }}
  trail.delete(short);
  rankMemo[short] = v;
  return v;
}}
for (const b of DATA.beads) rank(b.short, new Set());

const landedHost = document.querySelector("#landed");
const shelf = document.querySelector("#shelf");
const columns = document.querySelector("#columns");
const flow = document.querySelector("#flow");
const edges = document.querySelector("#edges");
const dock = document.querySelector("#dock");
const scrim = document.querySelector("#scrim");
const search = document.querySelector(".search");

function el(tag, className, text) {{
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}}

function taskStatus(b) {{
  if (b.status === "closed") return "complete";
  if (b.status === "deferred") return "deferred";
  if (b.status === "in_progress") return "in progress";
  if (b.assigned) return "assigned";
  return NEXT.has(b.short) ? "next" : "waiting";
}}

function chipFor(short) {{
  const b = byShort[short];
  if (!b) return el("span", "chip", short);
  const cls = b.status === "closed" ? " is-done" : b.status === "deferred" ? " is-defer" : NEXT.has(short) ? " is-next" : "";
  const chip = el("button", "chip" + cls, short);
  chip.type = "button";
  chip.title = b.title;
  chip.dataset.short = short;
  chip.addEventListener("click", () => show(short, true));
  return chip;
}}

if (byShort.g2a) {{
  const epicChip = el("button", "chip", "epic: g2a");
  epicChip.type = "button";
  epicChip.dataset.short = "g2a";
  epicChip.addEventListener("click", () => show("g2a", false));
  document.querySelector(".legend").prepend(epicChip);
}}

for (const item of DATA.landed) {{
  const card = el("article", "feature is-done");
  card.append(el("h2", "", item.name), el("p", "", item.line));
  const chips = el("div", "chips");
  chips.append(el("span", "chip is-done", "done"));
  for (const s of item.ids) chips.append(chipFor(s));
  card.append(chips);
  landedHost.append(card);
}}

for (const feat of DATA.features) {{
  const done = feat.ids.filter((s) => byShort[s]?.status === "closed").length;
  const next = feat.ids.filter((s) => byShort[s]?.status === "open" && NEXT.has(s)).length;
  const defer = feat.ids.filter((s) => byShort[s]?.status === "deferred").length;
  const active = feat.ids.filter((s) => byShort[s]?.status === "in_progress" || byShort[s]?.assigned).length;
  const waiting = feat.ids.length - done - next - defer - active;
  const card = el("article", "feature" + (done === feat.ids.length ? " is-done" : ""));
  const parts = [];
  if (done) parts.push(done + " done");
  if (next) parts.push(next + " next");
  if (active) parts.push(active + " in progress");
  if (waiting) parts.push(waiting + " waiting");
  if (defer) parts.push(defer + " deferred");
  card.append(el("h2", "", feat.name), el("p", "", parts.join(" · ") + ". " + feat.line));
  const chips = el("div", "chips");
  for (const s of feat.ids) chips.append(chipFor(s));
  card.append(chips);
  shelf.append(card);
}}

for (const col of COLUMNS) {{
  const section = el("section", "column");
  section.dataset.column = col.id;
  const members = DATA.beads
    .filter((b) => b.column === col.id && b.status !== "closed")
    .sort((a, b) => rankMemo[a.short] - rankMemo[b.short] || a.priority - b.priority || a.short.localeCompare(b.short));
  const nextCount = members.filter((b) => NEXT.has(b.short)).length;
  const deferCount = members.filter((b) => b.status === "deferred").length;
  const activeCount = members.filter((b) => b.status === "in_progress" || b.assigned).length;
  const waitCount = members.length - nextCount - deferCount - activeCount;
  const tallies = [];
  if (nextCount) tallies.push(nextCount + " next");
  if (activeCount) tallies.push(activeCount + " in progress");
  if (waitCount) tallies.push(waitCount + " waiting");
  if (deferCount) tallies.push(deferCount + " deferred");
  const head = document.createElement("header");
  head.append(el("div", "kicker", col.kicker), el("h3", "", col.name), el("div", "when", col.when + (tallies.length ? " · " + tallies.join(", ") : "")));
  const stack = el("div", "stack");
  for (const b of members) {{
    const ready = NEXT.has(b.short);
    const isDefer = b.status === "deferred";
    const btn = el("button", "bead " + (ready ? "is-next" : isDefer ? "is-defer" : "is-wait"));
    btn.type = "button";
    btn.dataset.short = b.short;
    btn.style.borderLeftColor = ready ? "var(--amber)" : col.accent;
    const idRow = el("span", "id");
    idRow.append(el("span", "", b.short));
    const state = taskStatus(b);
    const flag = state + (state === "waiting" && b.priority > 1 ? " · P" + b.priority : "");
    idRow.append(el("span", "", flag));
    btn.append(idRow, el("span", "name", b.title));
    if (b.foot) btn.append(el("span", "foot", b.foot));
    btn.addEventListener("click", () => show(b.short, false));
    stack.append(btn);
  }}
  section.append(head, stack);
  columns.append(section);
}}

function nodeBox(short) {{
  const node = document.querySelector('.bead[data-short="' + short + '"]');
  if (!node) return null;
  const flowBox = flow.getBoundingClientRect();
  const box = node.getBoundingClientRect();
  return {{
    left: box.left - flowBox.left + flow.scrollLeft,
    right: box.right - flowBox.left + flow.scrollLeft,
    top: box.top - flowBox.top,
    mid: box.top - flowBox.top + box.height / 2
  }};
}}

function marker(id, color) {{
  const node = document.createElementNS("http://www.w3.org/2000/svg", "marker");
  node.setAttribute("id", id);
  node.setAttribute("viewBox", "0 0 8 8");
  node.setAttribute("markerWidth", "7");
  node.setAttribute("markerHeight", "7");
  node.setAttribute("refX", "7");
  node.setAttribute("refY", "4");
  node.setAttribute("orient", "auto");
  const head = document.createElementNS("http://www.w3.org/2000/svg", "path");
  head.setAttribute("d", "M0,0 L8,4 L0,8 Z");
  head.setAttribute("fill", color);
  node.append(head);
  return node;
}}

function draw() {{
  const width = columns.scrollWidth;
  const height = Math.max(columns.scrollHeight, flow.scrollHeight);
  flow.style.minHeight = height + "px";
  edges.setAttribute("viewBox", "0 0 " + width + " " + height);
  edges.replaceChildren(marker("arrow", "#c4b49a"), marker("arrow-back", "#b4483a"), marker("arrow-hot", "#9a3412"));
  const index = Object.fromEntries(COLUMNS.map((c, i) => [c.id, i]));
  for (const b of DATA.beads) {{
    for (const blocker of b.blockers) {{
      const from = nodeBox(blocker);
      const to = nodeBox(b.short);
      if (!from || !to) continue;
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      const sameCol = (index[byShort[blocker]?.column] ?? 0) === (index[b.column] ?? 0);
      const back = (index[byShort[blocker]?.column] ?? 0) > (index[b.column] ?? 0);
      if (sameCol) {{
        const x = from.right;
        const y1 = from.mid;
        const y2 = to.mid;
        const bulge = x + 16;
        path.setAttribute("d", "M " + x + " " + y1 + " C " + bulge + " " + y1 + ", " + bulge + " " + y2 + ", " + x + " " + y2);
      }} else {{
        const x1 = back ? from.left : from.right;
        const x2 = back ? to.right : to.left;
        const y1 = from.mid;
        const y2 = to.mid;
        const bend = Math.max(32, Math.abs(x2 - x1) * 0.45);
        const c1 = back ? x1 - bend : x1 + bend;
        const c2 = back ? x2 + bend : x2 - bend;
        path.setAttribute("d", "M " + x1 + " " + y1 + " C " + c1 + " " + y1 + ", " + c2 + " " + y2 + ", " + x2 + " " + y2);
      }}
      path.dataset.from = blocker;
      path.dataset.to = b.short;
      path.setAttribute("marker-end", back ? "url(#arrow-back)" : "url(#arrow)");
      if (back) path.classList.add("is-back");
      edges.append(path);
    }}
  }}
}}

function section(host, label, text) {{
  if (!text) return;
  host.append(el("h3", "", label), el("p", "", text));
}}

function linkList(host, label, shorts) {{
  const items = shorts.filter((s) => byShort[s]);
  if (!items.length) return;
  host.append(el("h3", "", label));
  const list = el("ul");
  for (const s of items) {{
    const li = el("li");
    const btn = el("button", "link", s + "  " + byShort[s].title);
    btn.type = "button";
    btn.addEventListener("click", () => show(s, true));
    li.append(btn);
    list.append(li);
  }}
  host.append(list);
}}

function show(short, scroll) {{
  const b = byShort[short];
  if (!b) return;
  const near = new Set([short, ...b.blockers, ...(dependents[short] || [])]);
  document.querySelectorAll("[data-short]").forEach((node) => {{
    node.classList.toggle("is-hot", node.dataset.short === short);
    node.classList.toggle("is-near", near.has(node.dataset.short));
  }});
  flow.classList.add("has-focus");
  edges.querySelectorAll("path").forEach((path) => {{
    const hot = path.dataset.from === short || path.dataset.to === short;
    path.classList.toggle("is-hot", hot);
    path.setAttribute("marker-end", hot ? "url(#arrow-hot)" : path.classList.contains("is-back") ? "url(#arrow-back)" : "url(#arrow)");
  }});
  dock.hidden = false;
  dock.scrollTop = 0;
  scrim.hidden = false;
  document.body.style.overflow = "hidden";
  dock.replaceChildren();
  const close = el("button", "close", "\u00d7");
  close.type = "button";
  close.setAttribute("aria-label", "Close");
  close.addEventListener("click", clearFocus);
  dock.append(close, el("p", "eyebrow", b.id), el("h2", "", b.title));
  const meta = el("div", "meta");
  const statusLabel = taskStatus(b);
  const statusClass = b.status === "closed" ? "is-done" : b.status === "deferred" ? "is-defer" : NEXT.has(short) ? "is-next" : "is-wait";
  meta.append(el("span", "pill " + statusClass, statusLabel), el("span", "pill", b.type), el("span", "pill", "P" + b.priority));
  for (const lbl of (b.labels || [])) meta.append(el("span", "pill is-wait", lbl));
  dock.append(meta);
  section(dock, "Where it stands", b.stand);
  section(dock, "What it is", b.description);
  section(dock, "Done when", b.acceptance);
  section(dock, "Notes", b.notes);
  linkList(dock, "Waits on", b.blockers);
  linkList(dock, "Frees", dependents[short] || []);
  if (NEXT.has(short)) {{
    dock.append(el("h3", "", "Claim this task"), el("code", "", "bd update " + b.id + " --claim"),
      el("p", "", "Check the latest board first. Include your claim with your branch or coordinate in the PR."));
  }}
  if (scroll) {{
    const node = document.querySelector('.bead[data-short="' + short + '"]');
    if (node) node.scrollIntoView({{ block: "nearest", inline: "nearest" }});
  }}
}}

search.addEventListener("input", () => {{
  const q = search.value.trim().toLowerCase();
  document.querySelectorAll(".bead, .chip").forEach((node) => {{
    const b = byShort[node.dataset.short];
    if (!b) return;
    const hay = (b.id + " " + b.short + " " + b.title + " " + b.description + " " + b.stand + " " + (b.labels || []).join(" ")).toLowerCase();
    node.classList.toggle("is-dim", q.length > 0 && !hay.includes(q));
  }});
}});

function clearFocus() {{
  flow.classList.remove("has-focus");
  document.querySelectorAll(".is-near, .is-hot").forEach((n) => n.classList.remove("is-near", "is-hot"));
  edges.querySelectorAll("path").forEach((p) => {{
    p.classList.remove("is-hot");
    p.setAttribute("marker-end", p.classList.contains("is-back") ? "url(#arrow-back)" : "url(#arrow)");
  }});
  dock.hidden = true;
  scrim.hidden = true;
  dock.replaceChildren();
  document.body.style.overflow = "";
}}

draw();
window.addEventListener("resize", draw);
if (document.fonts && document.fonts.ready) document.fonts.ready.then(draw);
requestAnimationFrame(draw);
clearFocus();
scrim.addEventListener("click", clearFocus);
if (location.hash.length > 1) {{
  const linked = location.hash.slice(1);
  if (byShort[linked]) show(linked, false);
}}
window.addEventListener("keydown", (e) => {{
  if (e.key === "Escape") clearFocus();
}});
</script>
</body>
</html>
"""


def main() -> int:
    beads = load_beads()
    next_ids = sorted(b["short"] for b in beads if b["claimable"])
    data = {"beads": beads, "landed": LANDED, "features": FEATURES}
    snapshot = datetime.now(timezone.utc).strftime("%d %b %Y")
    html = HTML_TEMPLATE.format(
        snapshot=snapshot,
        data_json=json.dumps(data, ensure_ascii=False).replace("<", r"\u003c"),
        columns_json=json.dumps(COLUMNS, ensure_ascii=False),
        column_of_json=json.dumps(COLUMN_OF, ensure_ascii=False),
        next_json=json.dumps(next_ids, ensure_ascii=False),
    )
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(beads)} beads, next={next_ids})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
