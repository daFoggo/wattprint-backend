"""Docs link checker (stdlib only).

usage: check_links.py [repo] [--paths | --deleted LIST | --self-test] [--baseline FILE | --compare FILE]
Default mode checks relative markdown links. Run from anywhere; root = workspace holding the repos.
"""

import argparse, os, re, sys, tempfile
from urllib.parse import unquote
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
REPOS = ["wattprint-fastapi", "wattprint-nextjs", "wattprint-expo", "wattprint-agent"]
SKIP = {
    "node_modules",
    ".git",
    ".venv",
    "dataset",
    ".agents",
    ".next",
    "dist",
    "build",
    "out",
    "__pycache__",
    ".turbo",
    ".expo",
    "coverage",
    ".pytest_cache",
    ".ruff_cache",
}
EXTS = {".md", ".py", ".ts", ".tsx", ".yml", ".json", ".toml"}
HISTORY = ("docs/work/", "docs/superpowers/", ".superpowers/")
LINK = re.compile(r"\[[^\]]*\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")
TICK = re.compile(r"`([^`\n]+)`")
PATH = re.compile(r"^(?:apps|app|src|packages|scripts|docs)/[\w./@\[\]()-]+$")


def files(root, repos, exts):
    for repo in repos:
        for dp, dns, fns in os.walk(root / repo):
            dns[:] = [x for x in dns if x not in SKIP]
            for fn in fns:
                if Path(fn).suffix in exts:
                    yield Path(dp) / fn


def rel(root, p):
    return p.relative_to(root).as_posix()


def prose(p):
    """Markdown lines outside fenced code blocks."""
    fence = False
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence:
            yield line


def scan(root, repos, mode, deleted=()):
    out = set()
    if mode == "deleted":
        for p in files(root, repos, EXTS):
            text = p.read_text(encoding="utf-8", errors="replace")
            out |= {f"deleted|{rel(root, p)}|{n}" for n in deleted if n in text}
        return out
    for p in files(root, repos, {".md"}):
        r = rel(root, p)
        repo_dir = root / r.split("/")[0]
        for line in prose(p):
            if mode == "links":
                for t in LINK.findall(line):
                    t = unquote(t.split("#")[0].split("?")[0])
                    if t and not re.match(r"^(?:[a-z]+:|/)", t) and not (p.parent / t).exists():
                        out.add(f"link|{r}|{t}")
            else:
                for t in TICK.findall(line):
                    t = re.sub(r":\d+(?:-\d+)?$", "", t.strip()).rstrip(".,;")
                    if not PATH.match(t):
                        continue
                    if not any(
                        (b / t).exists() for b in [repo_dir, p.parent, *(root / x for x in repos)]
                    ):
                        out.add(f"path|{r}|{t}")
    return out


def is_history(line):
    return line.split("|")[1].startswith(HISTORY) or any(
        f"/{h}" in line.split("|")[1] for h in HISTORY
    )


def self_test():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        w = lambda f, s: (
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            or (root / f).write_text(s, encoding="utf-8")
        )
        w(
            "r/README.md",
            "[ok](docs/a.md) [bad](docs/zz.md) [web](https://x.io) [anc](docs/a.md#h)\n"
            "`app/main.py` `app/gone.py` `app/*.py` `src/x.ts:12`\n```\n[fenced](nope.md)\n```\n",
        )
        w("r/docs/a.md", "x")
        w("r/app/main.py", "import oldname")
        w("r/src/x.ts", "")
        w("r/docs/work/h/n.md", "[hist](missing.md) oldname")
        w("r/node_modules/p/README.md", "[skip](missing.md)")
        assert scan(root, ["r"], "links") == {
            "link|r/README.md|docs/zz.md",
            "link|r/docs/work/h/n.md|missing.md",
        }
        assert scan(root, ["r"], "paths") == {"path|r/README.md|app/gone.py"}
        d = scan(root, ["r"], "deleted", ["oldname"])
        assert d == {"deleted|r/app/main.py|oldname", "deleted|r/docs/work/h/n.md|oldname"}, d
        assert [x for x in d if is_history(x)] == ["deleted|r/docs/work/h/n.md|oldname"]
    print("self-test ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", choices=REPOS)
    ap.add_argument("--paths", action="store_true")
    ap.add_argument("--deleted", metavar="FILE")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--baseline", metavar="FILE")
    ap.add_argument("--compare", metavar="FILE")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    repos = [a.repo] if a.repo else REPOS
    names = []
    if a.deleted:
        names = [
            x.strip().strip("`")
            for x in Path(a.deleted).read_text(encoding="utf-8").splitlines()
            if x.strip() and not x.startswith("#")
        ]
    mode = "deleted" if a.deleted else "paths" if a.paths else "links"
    found = scan(ROOT, repos, mode, names)
    if a.baseline:
        Path(a.baseline).parent.mkdir(parents=True, exist_ok=True)
        Path(a.baseline).write_text("".join(f"{x}\n" for x in sorted(found)), encoding="utf-8")
    known = set(Path(a.compare).read_text(encoding="utf-8").split()) if a.compare else set()
    hist = sorted(x for x in found if is_history(x))
    bad = sorted(x for x in found if not is_history(x) and x not in known)
    for x in bad:
        print("PROBLEM", x)
    print(
        f"{mode}: {len(found)} total, {len(hist)} history, {len(bad)} failing"
        + (f" (baseline: {len(known)})" if a.compare else "")
    )
    return 1 if bad and not a.baseline else 0


if __name__ == "__main__":
    sys.exit(main())
