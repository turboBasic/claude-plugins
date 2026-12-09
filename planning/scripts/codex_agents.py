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
    for path in sorted(src.glob("*.md")):
        (out / f"{path.stem}.toml").write_text(to_toml(path.read_text()))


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
