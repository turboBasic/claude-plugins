#!/usr/bin/env python3
# Converts the plugin's Claude Code agents (planning/agents/*.md) into Codex custom-agent TOML, so
# Codex gets the same agents without a second copy being committed. Standard library only, per ADR 0002.
# `model` and `tools` are dropped on purpose: `model` holds a Claude alias (`opus`) that a ChatGPT-account
# Codex rejects, and Codex has no `tools` field, so Codex keeps its own model.
# `effort` maps to `model_reasoning_effort`.
import argparse
import json
import sys
import tempfile
from pathlib import Path

AGENTS = Path(__file__).resolve().parent.parent / "agents"


def split_header(text):
    # The header is flat `key: value` lines between two `---` fences, so no YAML parser is needed.
    _, header, body = text.split("---\n", 2)
    fields = {}
    for line in header.splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields, body.strip("\n") + "\n"


def to_toml(text):
    fields, body = split_header(text)
    body = body.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    out = [
        f"name = {json.dumps(fields['name'])}",
        f"description = {json.dumps(fields['description'], ensure_ascii=False)}",
        f'developer_instructions = """\n{body}"""',
    ]
    if fields.get("effort"):
        out.append(f"model_reasoning_effort = {json.dumps(fields['effort'])}")
    return "\n".join(out) + "\n"


def convert(src, out):
    out.mkdir(parents=True, exist_ok=True)
    # The output folder may hold agents the user wrote, so only what an earlier run recorded is pruned.
    # Named after the plugin, not its folder: an installed plugin sits in a versioned folder.
    plugin = json.loads((src.parent / ".claude-plugin" / "plugin.json").read_text())[
        "name"
    ]
    manifest = out / f".{plugin}-agents"
    previous = manifest.read_text().split() if manifest.exists() else []
    written = []
    for path in sorted(src.glob("*.md")):
        (out / f"{path.stem}.toml").write_text(to_toml(path.read_text()))
        written.append(f"{path.stem}.toml")
    for name in previous:
        if name not in written and Path(name).name == name and (out / name).exists():
            (out / name).unlink()
    manifest.write_text("".join(f"{name}\n" for name in written))


def self_check():
    import tomllib

    sample = (
        "---\nname: x\ndescription: d: with colon\ntools: Read\nmodel: opus\neffort: high\n---\n\n"
        'body \\ and """ quotes\n'
    )
    parsed = tomllib.loads(to_toml(sample))
    assert parsed["name"] == "x"
    assert parsed["description"] == "d: with colon"
    assert parsed["developer_instructions"] == 'body \\ and """ quotes\n'
    assert parsed["model_reasoning_effort"] == "high"
    assert "model" not in parsed and "tools" not in parsed
    assert "model_reasoning_effort" not in tomllib.loads(
        to_toml(sample.replace("effort: high\n", ""))
    )
    with tempfile.TemporaryDirectory() as tmp:
        convert(AGENTS, Path(tmp))
        for toml in Path(tmp).glob("*.toml"):
            tomllib.loads(toml.read_text())
        assert len(list(Path(tmp).glob("*.toml"))) == len(list(AGENTS.glob("*.md")))
    with tempfile.TemporaryDirectory() as tmp:
        agents, out = Path(tmp) / "plug" / "agents", Path(tmp) / "out"
        agents.mkdir(parents=True)
        (agents.parent / ".claude-plugin").mkdir()
        (agents.parent / ".claude-plugin" / "plugin.json").write_text(
            '{"name": "plug"}'
        )
        for name in ("a", "b"):
            (agents / f"{name}.md").write_text(
                sample.replace("name: x", f"name: {name}")
            )
        out.mkdir()
        (out / "mine.toml").write_text("keep")
        convert(agents, out)
        (agents / "b.md").unlink()
        convert(agents, out)
        assert sorted(p.name for p in out.glob("*.toml")) == ["a.toml", "mine.toml"]
    print("self-check ok")


def main():
    parser = argparse.ArgumentParser(
        description="Convert Claude Code agent files to Codex custom-agent TOML."
    )
    parser.add_argument(
        "agents", nargs="?", type=Path, default=AGENTS, help="folder of agent .md files"
    )
    parser.add_argument("--out", type=Path, help="folder to write <name>.toml into")
    parser.add_argument(
        "--self-check", action="store_true", help="assert over the pure converter"
    )
    args = parser.parse_args()
    if args.self_check:
        self_check()
    elif args.out:
        convert(args.agents, args.out)
    else:
        parser.error("give --out or --self-check")


if __name__ == "__main__":
    sys.exit(main())
