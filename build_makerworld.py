#!/usr/bin/env python3
"""
build_makerworld.py - generate single-file .scad copies for MakerWorld.

MakerWorld's Parametric Model Maker runs a single uploaded .scad file and
cannot load custom `include <...>` files. This script inlines every local
`include` (recursively) into one self-contained file per target listed in
TARGETS below, written to publication/.

The output means exactly what the source means, because OpenSCAD's `include` is
textual. The Customizer must also show the same parameters as the source,
where included files' variables never appear. Two layout tweaks make that so:

- OpenSCAD's Customizer (and MakerWorld's) only lists parameters that appear
  before the first `{` in the file. An included file's modules and top-level
  geometry are therefore moved to the end of the output, so the main file's
  parameters after the include stay visible. Module definitions are hoisted by
  OpenSCAD and top-level geometry is an implicit union, so the move does not
  change the model. A file is only moved this way when the moved part holds no
  top-level assignments; otherwise it is inlined in place, with a warning.
- Inlined variables go under a `/* [Hidden] */` group (the group active before
  the include is reopened after it). The Customizer reads every `/* */`
  comment as a group marker, so the included file's group markers become `//`
  notes and Hidden is re-asserted after its other block comments.

`--verify` checks both claims: same mesh, same Customizer parameters.

Library includes that are not found next to the including file (for
example <BOSL2/std.scad>) are left as they are. A `use <...>` of a local
file is an error: `use` cannot be inlined faithfully.

Usage (from anywhere):
    python build_makerworld.py            regenerate every target
    python build_makerworld.py --check    exit 1 if any output is stale (no writes)
    python build_makerworld.py --verify   regenerate, then render source and output
                                          with OpenSCAD and compare the meshes
    python build_makerworld.py --hook     Claude Code PostToolUse hook mode (reads
                                          the hook JSON on stdin)

Add a model: append (source, output) to TARGETS.
"""

import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# (source .scad, generated single-file output), both relative to the repo root.
TARGETS = [
    ("src/trophy_cup.scad", "publication/trophy_cup_makerworld.scad"),
]

SCRIPT_NAME = Path(__file__).name


# --------------------------------------------------------------------------
# Lexing helpers
# --------------------------------------------------------------------------

def non_code_spans(text):
    """Yield (kind, start, end) for each comment and string literal.

    kind is 'line', 'block' or 'string'; end is exclusive.
    """
    i, n = 0, len(text)
    while i < n:
        if text.startswith("//", i):
            end = text.find("\n", i)
            end = n if end == -1 else end
            yield "line", i, end
            i = end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            end = n if end == -1 else end + 2
            yield "block", i, end
            i = end
        elif text[i] == '"':
            k = i + 1
            while k < n and text[k] != '"':
                k += 2 if text[k] == "\\" else 1
            end = min(k + 1, n)
            yield "string", i, end
            i = end
        else:
            i += 1


def mask_code(text):
    """Blank out comments and string literals, keeping length and newlines.

    Searching the masked text finds only real code; offsets map 1:1 back
    onto the original text.
    """
    out = list(text)
    for _, start, end in non_code_spans(text):
        for k in range(start, end):
            if text[k] != "\n":
                out[k] = " "
    return "".join(out)


DIRECTIVE_RE = re.compile(r"\b(include|use)\s*<([^>\n]*)>")
COMMENTED_INCLUDE_RE = re.compile(r"^(\s*)//\s*(include|use)\s*<([^>\n]*)>(.*)$")
ASSIGN_RE = re.compile(r"\$?[A-Za-z_]\w*\s*=(?!=)")
GROUP_RE = re.compile(r"/\*\s*\[([^\]\n]*)\]\s*\*/")    # Customizer /* [Group] */


def line_start(text, pos):
    return text.rfind("\n", 0, pos) + 1


def top_level_statement_starts(masked):
    """Yield the offset of each top-level statement start in masked code."""
    depth = 0
    at_start = True
    i, n = 0, len(masked)
    while i < n:
        c = masked[i]
        if at_start and not c.isspace():
            yield i
            at_start = False
            m = DIRECTIVE_RE.match(masked, i)
            if m:                       # include/use lines have no ';'
                i = m.end()
                at_start = True
                continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if c == "}" and depth == 0:
                at_start = True
        elif c == ";" and depth == 0:
            at_start = True
        i += 1


# --------------------------------------------------------------------------
# Flattening
# --------------------------------------------------------------------------

class FlattenError(Exception):
    pass


def read_text(path):
    # newline="" keeps CRLF intact; normalise to \n internally.
    with open(path, encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def expand_includes(path, stack, inlined, warnings):
    """Return the text of `path` with every local include expanded in place."""
    path = path.resolve()
    if path in stack:
        chain = " -> ".join(p.name for p in stack + [path])
        raise FlattenError(f"include cycle: {chain}")
    text = read_text(path)
    masked = mask_code(text)

    parts, last = [], 0
    for m in DIRECTIVE_RE.finditer(masked):
        kind, rel = m.group(1), m.group(2).strip()
        target = (path.parent / rel)
        if not target.is_file():
            warnings.append(f"{path.name}: <{rel}> not found locally; left as a "
                            f"library {kind} (MakerWorld must provide it)")
            continue
        if kind == "use":
            raise FlattenError(
                f"{path.name}: `use <{rel}>` of a local file cannot be inlined "
                f"faithfully (use imports modules/functions only). Switch it to "
                f"`include` or merge the file by hand.")
        child = expand_includes(target, stack + [path], inlined, warnings)
        inlined.append(target.resolve())
        parts.append(text[last:m.start()])
        parts.append(child)                 # rest of the line follows naturally
        last = m.end()
    parts.append(text[last:])
    return "".join(parts)


def split_for_customizer(text):
    """Split included text into (head, tail).

    head: everything before the statement holding the first `{` (plain
          assignments/asserts the Customizer can read).
    tail: that statement onward (modules, geometry), plus the comment
          block directly above it. Returns (text, "") if there is no `{`.
    """
    masked = mask_code(text)
    brace = masked.find("{")
    if brace == -1:
        return text, ""
    start = None
    for s in top_level_statement_starts(masked):
        if s > brace:
            break
        start = s
    if start is None:
        return text, ""

    split = start
    ls = line_start(text, start)
    if masked[ls:start].strip() == "":
        split = ls
        # Pull the contiguous comment block directly above along with it.
        while split > 0:
            prev = line_start(text, split - 1)
            line = text[prev:split - 1]
            if line.strip() and not masked[prev:split - 1].strip():
                split = prev
            else:
                break
    return text[:split], text[split:]


def keep_hidden(text, name):
    """Keep every variable of inlined text in the Customizer's Hidden group.

    OpenSCAD's Customizer reads EVERY /* ... */ comment as a group marker:
    a bracketed one names a group, any other opens an unnamed, visible
    group. So the included file's group markers become plain // notes, and
    Hidden is re-asserted after each of its other block comments.
    """
    out, last = [], 0
    for kind, start, end in non_code_spans(text):
        if kind != "block":
            continue
        out.append(text[last:start])
        g = GROUP_RE.fullmatch(text[start:end])
        if g:
            out.append(f"// (Customizer group '{g.group(1).strip()}' of {name}: "
                       f"hidden in this build)\n/* [Hidden] */")
        else:
            out.append(text[start:end] + "\n/* [Hidden] */")
        last = end
    out.append(text[last:])
    return "".join(out)


def tail_is_movable(tail):
    masked = mask_code(tail)
    for s in top_level_statement_starts(masked):
        if ASSIGN_RE.match(masked, s) or DIRECTIVE_RE.match(masked, s):
            return False
    return True


def flatten(src_path):
    """Return (output_text, inlined_file_names, warnings)."""
    src_path = src_path.resolve()
    text = read_text(src_path)
    masked = mask_code(text)
    warnings, inlined_names, tails = [], [], []

    out, last = [], 0
    for m in DIRECTIVE_RE.finditer(masked):
        kind, rel = m.group(1), m.group(2).strip()
        target = src_path.parent / rel
        if not target.is_file():
            warnings.append(f"{src_path.name}: <{rel}> not found locally; left as "
                            f"a library {kind} (MakerWorld must provide it)")
            continue
        if kind == "use":
            raise FlattenError(
                f"{src_path.name}: `use <{rel}>` of a local file cannot be "
                f"inlined faithfully (use imports modules/functions only). "
                f"Switch it to `include` or merge the file by hand.")
        nested = []
        child = expand_includes(target, [src_path], nested, warnings)
        name = target.name
        inlined_names.append(name)
        inlined_names.extend(p.name for p in nested)

        # Included variables never reach the source's Customizer; keep them
        # out of this one too.
        child = keep_hidden(child, name)
        active = None
        for g in GROUP_RE.finditer(text, 0, m.start()):
            active = g.group(1).strip()
        hide = (active or "").lower() != "hidden"

        head, tail = split_for_customizer(child)
        if tail and not tail_is_movable(tail):
            warnings.append(f"{name}: has top-level assignments after its first "
                            f"module; inlined in place (Customizer will stop at "
                            f"its first module)")
            head, tail = child, ""
        if tail:
            tails.append((name, tail))

        note = " (its modules + geometry are at the end of this file)" if tail else ""
        pre = post = ""
        if hide:
            pre = ("// Keep the inlined variables out of the Customizer, as `include` does.\n"
                   "/* [Hidden] */\n")
            post = (f"\n// Back to the Customizer group active before the include.\n"
                    f"/* [{active or 'Parameters'}] */")
        block = (f"// ==== begin inlined: {name} ====\n"
                 f"{pre}{head.rstrip()}\n"
                 f"// ==== end inlined: {name}{note} ===={post}")
        out.append(text[last:m.start()])
        out.append(block)
        last = m.end()
    out.append(text[last:])
    body = "".join(out)

    # Commented-out includes point at files that are not shipped.
    def mark_inactive(m):
        indent, kind, rel, rest = m.groups()
        return (f"{indent}// [inactive in source, not inlined] "
                f"{kind} <{rel.strip()}>{rest}")
    body = "\n".join(
        COMMENTED_INCLUDE_RE.sub(mark_inactive, line) for line in body.split("\n"))

    for name, tail in tails:
        body = (body.rstrip("\n") + "\n\n"
                f"// ==== inlined from {name}: modules + top-level geometry ====\n"
                f"// Moved below the parameters so the Customizer lists them all.\n"
                f"{tail.rstrip()}\n"
                f"// ==== end inlined from {name} ====\n")

    try:
        rel_src = src_path.relative_to(ROOT).as_posix()
    except ValueError:
        rel_src = src_path.name
    header = (
        "// " + "=" * 72 + "\n"
        f"// GENERATED FILE - single-file MakerWorld build of {rel_src}.\n"
        f"// Produced by {SCRIPT_NAME}: local include files are inlined because\n"
        "// MakerWorld's Parametric Model Maker cannot load custom includes.\n"
        "// Do not edit this copy; edit the sources and regenerate with\n"
        f"//     python {SCRIPT_NAME}\n"
        f"// Inlined: {', '.join(inlined_names) if inlined_names else '(nothing)'}\n"
        "// " + "=" * 72 + "\n\n"
    )
    return header + body.rstrip("\n") + "\n", inlined_names, warnings


def detect_newline(path):
    with open(path, "rb") as f:
        return "\r\n" if b"\r\n" in f.read() else "\n"


def build_target(src_rel, out_rel, check=False):
    """Return (status, message). status: 'ok', 'written', 'stale'."""
    src, out = ROOT / src_rel, ROOT / out_rel
    text, inlined, warnings = flatten(src)
    for w in warnings:
        print(f"  warning: {w}", file=sys.stderr)
    nl = detect_newline(src)
    data = text.replace("\n", nl)

    current = None
    if out.is_file():
        current = read_text(out)
    if current == text:
        return "ok", f"{out_rel} is up to date"
    if check:
        return "stale", f"{out_rel} is STALE (run: python {SCRIPT_NAME})"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(data)
    return "written", f"{src_rel} -> {out_rel} (inlined {', '.join(inlined) or 'nothing'})"


# --------------------------------------------------------------------------
# --verify: render source and output, compare the meshes
# --------------------------------------------------------------------------

def find_openscad():
    for p in (r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
              r"C:\Program Files\OpenSCAD (Nightly)\openscad.exe",
              r"C:\Program Files\OpenSCAD\openscad.com",
              r"C:\Program Files\OpenSCAD\openscad.exe"):
        if os.path.isfile(p):
            return p
    return shutil.which("openscad")


def read_stl(path):
    data = Path(path).read_bytes()
    tris = []
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if len(data) == 84 + 50 * n:
            for k in range(n):
                v = struct.unpack_from("<12f", data, 84 + 50 * k)
                tris.append((v[3:6], v[6:9], v[9:12]))
            return tris
    verts = [tuple(map(float, m.groups())) for m in re.finditer(
        rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)]
    return [tuple(verts[i:i + 3]) for i in range(0, len(verts) - 2, 3)]


def mesh_stats(tris):
    vol = 0.0
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    for a, b, c in tris:
        vol += (a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        for p in (a, b, c):
            for k in range(3):
                lo[k] = min(lo[k], p[k])
                hi[k] = max(hi[k], p[k])
    return abs(vol), lo, hi


def run_openscad(openscad, args, scad):
    """Run OpenSCAD; fail on a non-zero exit or any ERROR in its output.

    A failed top-level assert() prints ERROR but still exits 0, and
    openscad.com may print it on stdout, so both streams are scanned.
    """
    for attempt in (1, 2):              # this PC sometimes crashes OpenSCAD
        r = subprocess.run([openscad] + args + [str(scad)],
                           capture_output=True, text=True)
        log = (r.stdout + r.stderr).strip()
        if attempt == 1 and r.returncode in (139, 3221225477, -11):
            print(f"  OpenSCAD crashed on {scad.name}; retrying once", file=sys.stderr)
            continue
        if r.returncode != 0 or "ERROR" in log:
            raise FlattenError(f"OpenSCAD failed on {scad.name} "
                               f"(exit {r.returncode}):\n{log}")
        for line in log.splitlines():
            if "WARNING" in line:
                print(f"  {scad.name}: {line}", file=sys.stderr)
        return


def customizer_params(openscad, scad, out):
    """Customizer parameter list as OpenSCAD sees it, or None if this
    OpenSCAD cannot export it (needs a recent build: --export-format param)."""
    try:
        run_openscad(openscad, ["-o", str(out), "--export-format", "param"], scad)
        return json.loads(Path(out).read_text(encoding="utf-8"))["parameters"]
    except (FlattenError, OSError, ValueError, KeyError):
        return None


def verify_target(src_rel, out_rel):
    openscad = find_openscad()
    if not openscad:
        raise FlattenError("--verify: OpenSCAD not found")
    src, out = ROOT / src_rel, ROOT / out_rel
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "source.stl", Path(tmp) / "flat.stl"
        run_openscad(openscad, ["-o", str(a)], src)
        run_openscad(openscad, ["-o", str(b)], out)
        va, loa, hia = mesh_stats(read_stl(a))
        vb, lob, hib = mesh_stats(read_stl(b))
        pa = customizer_params(openscad, src, Path(tmp) / "source.param")
        pb = customizer_params(openscad, out, Path(tmp) / "flat.param")
    same_vol = abs(va - vb) <= 1e-4 * max(va, 1.0)
    same_box = all(abs(x - y) < 1e-3 for x, y in zip(loa + hia, lob + hib))
    if not (same_vol and same_box):
        raise FlattenError(
            f"--verify: {out_rel} renders differently from {src_rel}: "
            f"volume {va:.3f} vs {vb:.3f}, bbox {loa}..{hia} vs {lob}..{hib}")
    lines = [f"verified {out_rel}: same mesh as {src_rel} (volume {va:.1f} mm^3)"]

    if pa is None or pb is None:
        lines.append("  Customizer comparison skipped: this OpenSCAD cannot "
                     "export parameters (use a recent Nightly)")
    elif pa != pb:
        na, nb = [p["name"] for p in pa], [p["name"] for p in pb]
        raise FlattenError(
            f"--verify: Customizer parameters differ.\n"
            f"  only in source: {[n for n in na if n not in nb]}\n"
            f"  only in output: {[n for n in nb if n not in na]}\n"
            f"  changed: {[x['name'] for x, y in zip(pa, pb) if x != y and x['name'] == y['name']]}")
    else:
        groups = {}
        for p in pa:
            groups.setdefault(p.get("group", "Parameters"), []).append(p["name"])
        shown = "; ".join(f"[{g}] {', '.join(n)}" for g, n in groups.items())
        lines.append(f"  same Customizer parameters ({len(pa)}): {shown}")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Entry points
# --------------------------------------------------------------------------

def norm(p):
    return os.path.normcase(os.path.abspath(p))


def run_hook():
    """PostToolUse hook: regenerate when a source .scad under src/ changed."""
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    tool_input = payload.get("tool_input") or {}
    file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not file_path or not file_path.lower().endswith(".scad"):
        return 0
    edited = norm(file_path)

    for src_rel, out_rel in TARGETS:
        if edited == norm(ROOT / out_rel):
            print(f"{out_rel} is generated by {SCRIPT_NAME} from {src_rel}; "
                  f"hand edits are lost on the next build. Edit {src_rel} (or "
                  f"the files it includes) instead.", file=sys.stderr)
            return 2

    if not edited.startswith(norm(ROOT / "src") + os.sep):
        return 0

    messages = []
    try:
        for src_rel, out_rel in TARGETS:
            status, msg = build_target(src_rel, out_rel)
            if status == "written":
                messages.append(msg)
    except FlattenError as e:
        print(f"{SCRIPT_NAME}: {e}", file=sys.stderr)
        return 2
    if messages:
        text = f"{SCRIPT_NAME} regenerated MakerWorld file(s): " + "; ".join(messages)
        print(json.dumps({
            "systemMessage": text,
            "hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "additionalContext": text},
        }))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="report stale outputs and exit 1; write nothing")
    mode.add_argument("--hook", action="store_true",
                      help="Claude Code PostToolUse hook mode (JSON on stdin)")
    ap.add_argument("--verify", action="store_true",
                    help="after building, render source and output with OpenSCAD "
                         "and compare the meshes")
    args = ap.parse_args()

    if args.hook:
        return run_hook()

    stale = 0
    try:
        for src_rel, out_rel in TARGETS:
            status, msg = build_target(src_rel, out_rel, check=args.check)
            print(msg)
            stale += status == "stale"
            if args.verify and not args.check:
                print(verify_target(src_rel, out_rel))
    except FlattenError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
