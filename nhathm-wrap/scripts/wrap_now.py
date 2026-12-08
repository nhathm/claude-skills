#!/usr/bin/env python3
"""Deterministic edits of hub/now.md, so Claude never rewrites the file by hand.

Usage:
  wrap_now.py <vault dir> show
      Print the file's projects as JSON: [{"name", "where", "next", "blocked", "updated"}].
  wrap_now.py <vault dir> set <project> --where TEXT --next TEXT [--blocked TEXT] [--now ISO]
      Create or replace the `## <project>` section (matched case-insensitively) and set
      front matter `updated`. Every other section and every other front matter line stays
      byte-identical. A new project is appended at the end. Prints {"path", "project", "created"}.

Format (the Hub parses it with parseNow() in nhathm/claude-hub, packages/vault/src/now.ts):
  ---
  updated: 2026-12-09T10:30:00+07:00
  ---
  # Now

  ## <project>
  - Where: ...
  - Next: ...
  - Blocked: none
  - Updated: YYYY-MM-DD HH:mm

Times are Vietnam time (UTC+7). Values are one line each. Exit code 2 with {"error": ...} on bad input.
"""
import datetime, json, os, re, sys

REL = os.path.join("hub", "now.md")
VN = datetime.timezone(datetime.timedelta(hours=7))
FIELD = re.compile(r"^\s*[-*]\s+(Where|Next|Blocked|Updated)\s*:\s*(.*?)\s*$", re.I)


def fail(msg):
    print(json.dumps({"error": msg}, ensure_ascii=False))
    sys.exit(2)


def one_line(s):
    s = " ".join(str(s or "").split())
    return s


def read(path):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def split(text):
    """(front matter lines without delimiters or None, body)."""
    m = re.match(r"---\n(.*?)\n---[ \t]*(?:\n|$)", text, re.S)
    if not m:
        return None, text
    return m.group(1).split("\n"), text[m.end():]


def sections(body):
    """Split the body into (preamble, [(name, text)]). Each text starts with its '## ' line."""
    lines = body.split("\n")
    starts = [i for i, l in enumerate(lines) if re.match(r"^##\s+\S", l)]
    if not starts:
        return body, []
    pre = "\n".join(lines[: starts[0]])
    out = []
    for n, i in enumerate(starts):
        j = starts[n + 1] if n + 1 < len(starts) else len(lines)
        name = re.match(r"^##\s+(.+?)\s*#*\s*$", lines[i]).group(1)
        out.append((name, "\n".join(lines[i:j])))
    return pre, out


def parse_section(text):
    d = {"where": None, "next": None, "blocked": None, "updated": None}
    for l in text.split("\n")[1:]:
        m = FIELD.match(l)
        if m:
            d[m.group(1).lower()] = m.group(2) or None
    return d


def render(name, where, nxt, blocked, stamp, trailing):
    body = f"## {name}\n- Where: {where}\n- Next: {nxt}\n- Blocked: {blocked}\n- Updated: {stamp}"
    return body + trailing


def cmd_show(vault):
    _, body = split(read(os.path.join(vault, REL)))
    _, secs = sections(body)
    print(json.dumps([{"name": n, **parse_section(t)} for n, t in secs], ensure_ascii=False, indent=1))


def cmd_set(vault, project, where, nxt, blocked, now):
    name = one_line(project)
    if not name or name.startswith("#"):
        fail("bad_project_name")
    where, nxt = one_line(where), one_line(nxt)
    if not where or not nxt:
        fail("where_and_next_required")
    blocked = one_line(blocked) or "none"
    now = now.astimezone(VN)
    iso = now.replace(microsecond=0).isoformat()
    stamp = now.strftime("%Y-%m-%d %H:%M")

    path = os.path.join(vault, REL)
    text = read(path)
    fm, body = split(text)
    if fm is None:
        fm, body = [], (body if body.strip() else "# Now\n")

    # Front matter: replace only the `updated:` line (or add it first).
    idx = next((i for i, l in enumerate(fm) if re.match(r"^updated\s*:", l)), None)
    if idx is None:
        fm = [f"updated: {iso}"] + fm
    else:
        fm = fm[:idx] + [f"updated: {iso}"] + fm[idx + 1:]

    pre, secs = sections(body)
    key = name.casefold()
    hit = next((i for i, (n, _) in enumerate(secs) if n.casefold() == key), None)
    if hit is None:
        if secs:
            # Keep exactly one blank line between the previous section and the new one.
            last_name, last = secs[-1]
            secs[-1] = (last_name, last.rstrip("\n") + "\n")
        else:
            pre = pre.rstrip("\n") + "\n"
        secs.append((name, render(name, where, nxt, blocked, stamp, "\n")))
    else:
        old_name, old = secs[hit]
        trailing = old[len(old.rstrip("\n")):]  # keep the blank lines that separated it from the next section
        if hit == len(secs) - 1 and not trailing:
            trailing = "\n"
        secs[hit] = (old_name, render(old_name, where, nxt, blocked, stamp, trailing))

    parts = [pre] + [t for _, t in secs]
    body = "\n".join(parts)
    out = "---\n" + "\n".join(fm) + "\n---\n" + body
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print(json.dumps({"path": REL, "project": secs[hit][0] if hit is not None else name, "created": hit is None}, ensure_ascii=False))


def main(argv):
    if len(argv) < 2:
        fail("usage: wrap_now.py <vault> show | set <project> --where T --next T [--blocked T] [--now ISO]")
    vault, cmd = argv[0], argv[1]
    if not os.path.isdir(vault):
        fail("vault_not_found")
    if cmd == "show":
        return cmd_show(vault)
    if cmd != "set" or len(argv) < 3:
        fail("unknown_command")
    project, opts, rest = argv[2], {}, argv[3:]
    while rest:
        flag = rest.pop(0)
        if flag not in ("--where", "--next", "--blocked", "--now") or not rest:
            fail(f"bad_option {flag}")
        opts[flag[2:]] = rest.pop(0)
    try:
        now = datetime.datetime.fromisoformat(opts["now"]) if "now" in opts else datetime.datetime.now(VN)
    except ValueError:
        fail("bad_now")
    if now.tzinfo is None:
        now = now.replace(tzinfo=VN)
    cmd_set(vault, project, opts.get("where"), opts.get("next"), opts.get("blocked"), now)


if __name__ == "__main__":
    main(sys.argv[1:])
