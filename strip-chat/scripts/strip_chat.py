"""Copy a Claude Code transcript, keeping only the words of the user and Claude."""
import argparse, json, os, re, sys, uuid
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
NOISE = ("<local-command-stdout>", "<local-command-stderr>", "<local-command-caveat>", "<bash-input>",
         "<bash-stdout>", "<bash-stderr>", "<task-notification>", "[Request interrupted by user")
NOTE = ("[Note added by the strip-chat skill, not typed by the user] This is a slimmed copy of an earlier "
        "chat. Tool calls, their outputs and tool screenshots were deleted, so Claude's messages above may "
        "mention work whose evidence is no longer shown. Re-read files before relying on their contents, and "
        "keep using tools normally.")


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # a line still being written
    return rows


def title_of(path):
    title = ai = ""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith('{"type":"custom-title"'):
                title = json.loads(line).get("customTitle") or title
            elif line.startswith('{"type":"ai-title"'):
                ai = json.loads(line).get("aiTitle") or ai
    return title or ai


def sessions():
    return sorted(ROOT.glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)


def find(target):
    files = sessions()
    hits = [p for p in files if p.stem == target]
    if not hits and re.fullmatch(r"[0-9a-f-]{6,}", target):
        hits = [p for p in files if p.stem.startswith(target)]
    if not hits:
        titled = [(p, title_of(p).lower()) for p in files]
        hits = [p for p, t in titled if t == target.lower()] or [p for p, t in titled if target.lower() in t]
    if len(hits) != 1:
        for p in hits:
            print(f"{p.stem}  {p.stat().st_size / 1e6:6.1f} MB  {title_of(p)}")
        sys.exit("Several chats match; pass an id." if hits else f"No chat matches {target!r}.")
    return hits[0]


def active_branch(rows):
    """Rows of the current branch in file order, without rewound ones."""
    nodes = {r["uuid"]: r for r in rows if r.get("uuid") and not r.get("isSidechain")}
    leaf = next((r["uuid"] for r in reversed(rows)
                 if r.get("uuid") in nodes and r["type"] in ("user", "assistant")), None)
    last = next((r for r in reversed(rows) if r["type"] == "last-prompt"), {})
    if last.get("explicit") and last.get("leafUuid") in nodes:
        leaf = last["leafUuid"]
    keep = set()
    while leaf in nodes and leaf not in keep:
        keep.add(leaf)
        leaf = nodes[leaf].get("parentUuid") or nodes[leaf].get("logicalParentUuid")
    # Parallel tool calls fork the chain: recover the other blocks of the same reply.
    replies = {r["message"].get("id") for u, r in nodes.items() if u in keep and r["type"] == "assistant"}
    out, seen = [], set()
    for r in rows:
        u = r.get("uuid")
        if u in nodes and u not in seen and (
                u in keep or r["type"] == "assistant" and r["message"].get("id") in replies):
            seen.add(u)
            out.append(nodes[u])
    return out


def zero(v):
    if isinstance(v, dict):
        return {k: zero(x) for k, x in v.items()}
    if isinstance(v, list):
        return []
    return 0 if isinstance(v, (int, float)) and not isinstance(v, bool) else v


BASE = ("isSidechain", "type", "uuid", "timestamp", "userType", "entrypoint", "cwd", "version", "gitBranch",
        "slug", "dataFlowOn")


def base(r):
    return {k: r[k] for k in BASE if k in r}


def clean_user(r, images):
    if r.get("isMeta"):
        return None
    kind = (r.get("origin") or {}).get("kind")
    if kind not in (None, "human"):
        return None
    content = r["message"]["content"]
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
    if any(b["type"] == "tool_result" for b in blocks):
        return None
    kept = []
    for b in blocks:
        if b["type"] == "text":
            t = b["text"].lstrip()
            local = r.get("rowSource") == "local" and t.startswith("<command-")
            if t and (kind == "human" or not (t.startswith(NOISE) or local)):
                kept.append(b)
        elif images or b["type"] not in ("image", "document"):
            kept.append(b)
    if not kept:
        return None
    out = base(r)
    for k in ("origin", "promptId", "promptSource", "permissionMode", "turnOrigin", "turnPromptId", "turnPosition",
              "imagePasteIds", "isCompactSummary", "isVisibleInTranscriptOnly", "rowSource"):
        if k in r:
            out[k] = r[k]
    out["message"] = {"role": "user", "content": content if isinstance(content, str) else kept}
    return out


def clean_assistant(r):
    if r.get("isApiErrorMessage") or r["message"].get("model") == "<synthetic>":  # filler, not Claude
        return None
    m = r["message"]
    text = [b for b in m["content"] if b["type"] == "text" and b["text"].strip()]
    if not text:
        return None
    out = base(r)
    out["message"] = {k: m[k] for k in ("model", "id", "type", "role") if k in m}
    # Old token counts would make the context meter think the copy is still full.
    out["message"].update(content=text, stop_reason="end_turn", stop_sequence=None, usage=zero(m.get("usage") or {}))
    return out


def clean(r, images):
    if r["type"] == "assistant":
        return clean_assistant(r)
    if r["type"] == "user":
        return clean_user(r, images)
    if r["type"] == "system" and r.get("subtype") == "compact_boundary":
        out = {**base(r), **{k: r[k] for k in ("subtype", "content", "level", "isMeta") if k in r}}
        out["compactMetadata"] = {k: v for k, v in (r.get("compactMetadata") or {}).items()
                                  if k not in ("preservedSegment", "preservedMessages")}
        return out
    a = r.get("attachment") or {}
    if a.get("type") == "queued_command" and (a.get("origin") or {}).get("kind") == "human":
        # A message the user typed while Claude was working.
        return clean_user({**base(r), "type": "user", "origin": a["origin"],
                           "message": {"role": "user", "content": a["prompt"]}}, images)
    return None


def strip(rows, images, current):
    branch = active_branch(rows)
    if current:  # leave out the /strip-chat request itself
        for i in range(len(branch) - 1, -1, -1):
            r = branch[i]
            if r["type"] == "user" and (r.get("origin") or {}).get("kind") == "human":
                if "<command-name>/strip-chat" in json.dumps(r["message"]["content"]):
                    branch = branch[:i]
                break
    out = []
    moved = []
    by_id = {r["uuid"]: r for r in branch}
    for r in branch:
        c = clean(r, images)
        if r.get("subtype") == "compact_boundary":
            pres = (r.get("compactMetadata") or {}).get("preservedMessages") or {}
            moved = [by_id[u] for u in pres.get("allUuids") or pres.get("uuids") or [] if u in by_id]
        if c:
            out.append(c)
        if r.get("isCompactSummary"):  # messages the compaction kept word for word
            for p in moved:
                extra = clean(p, images)
                if extra:
                    out.append({**extra, "uuid": str(uuid.uuid4())})
            moved = []
    return out


def words(rows):
    return sum(len(b.get("text", "")) if isinstance(b, dict) else 1
               for r in rows if "message" in r for b in r["message"]["content"])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?")
    ap.add_argument("--current", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.list or not a.target:
        for p in sessions()[:30]:
            print(f"{p.stem}  {p.stat().st_size / 1e6:6.1f} MB  {title_of(p)}")
        return
    src = find(a.target)
    rows = load(src)
    chat = strip(rows, not a.no_images, a.current)
    talk = [r for r in chat if "message" in r]
    if not talk:
        sys.exit("Nothing to keep: no conversation text found.")

    new = str(uuid.uuid4())
    last = talk[-1]
    chat.append({**base(last), "type": "user", "uuid": str(uuid.uuid4()), "isMeta": True,
                 "message": {"role": "user", "content": NOTE}})
    parent = None
    for r in chat:
        if r.get("subtype") == "compact_boundary":
            r["parentUuid"], r["logicalParentUuid"] = None, parent
        else:
            r["parentUuid"] = parent
        r["sessionId"] = new
        parent = r["uuid"]

    title = (title_of(src) or "chat").removesuffix(" (stripped)") + " (stripped)"
    origin = [s for r in rows if r["type"] == "derived-from" for s in r.get("sessions", [])]
    origin = list({json.dumps(s, sort_keys=True): s for s in origin}.values())
    head = [{"type": "derived-from", "v": 1, "sessionId": new,
             "sessions": origin + [{"type": "claude_code_session", "id": src.stem, "via": "resume"}]}]
    # Claude Code's record of which outside data the chat touched stays true for the copy, so it is kept.
    head += [{**r, "sessionId": new} for r in rows if r["type"] == "data-flow-records"]
    tail = [{"type": "custom-title", "customTitle": title, "sessionId": new}]
    data = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in head + chat + tail)

    tools = sum(b["type"] == "tool_use" for r in rows if r["type"] == "assistant" for b in r["message"]["content"])
    print(f"Source: {title_of(src) or src.stem} ({src.stem})")
    print(f"Kept {sum(r['type'] == 'user' for r in talk)} user and {sum(r['type'] == 'assistant' for r in talk)} "
          f"Claude messages, about {words(talk) // 4:,} tokens of text. Removed {tools} tool calls.")
    print(f"Size: {src.stat().st_size / 1e6:.1f} MB -> {len(data.encode()) / 1e6:.2f} MB")
    if a.dry_run:
        return print("Dry run: nothing written.")
    with open(src.with_name(new + ".jsonl"), "x", encoding="utf-8", newline="\n") as f:
        f.write(data)
    print(f"Open it with: /resume {new}")


if __name__ == "__main__":
    main()
