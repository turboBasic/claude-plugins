# AI Instructions

## What this repository is

A Claude Code and Codex **plugin marketplace**. It distributes the skills and agents shared across
turboBasic projects, so that a skill has one home instead of a diverged copy in every repo that wanted it.

It is public: nothing here may name an internal system, a ticket key, a hostname or a team.
Work-specific skills live in a separate org-hosted marketplace.

## Layout

`.claude-plugin/marketplace.json` is the Claude catalog, one entry per plugin. A plugin authored here
has a relative source (`./<plugin>`), holds only `plugin.json` in `.claude-plugin/`, and keeps
`skills/<name>/SKILL.md`, `commands/<name>.md` and `agents/<name>.md` at its root. A plugin owned by
another repository has none of that: it is that repository, sourced whole, and the entry names the skill
where it already lives — [ADR 0001](decisions/0001-a-plugin-owned-elsewhere-is-the-whole-repository.md).
Kebab-case for every directory and file name.

`.agents/plugins/marketplace.json` is the Codex catalog. Its entries point to the same four local plugin
directories, each of which carries a `.codex-plugin/plugin.json` compatibility manifest referencing the
existing `skills/` directory. Codex plugins package skills, and Claude commands become skills.
Documentation plugins
owned by other repositories stay out of this catalog until those repositories provide Codex plugin
manifests.

The root `.codex/config.toml` enables these four marketplace plugins for this repository. Each plugin's
`assets/icon.svg` is its Codex listing icon; skill bodies remain the shared source of workflow guidance.
`AGENTS.md` and `CLAUDE.md` point contributors to this instruction layer.

**A plugin here is prose, save for dependency-free Python under `scripts/`** —
[ADR 0002](decisions/0002-a-plugin-may-ship-dependency-free-scripts.md) is the allowance and what
reopens it. Such a script's checks are hooks in `.pre-commit-config.yaml` reached by a `mise` task; it
brings no `pyproject.toml`, no lockfile and no lint or type configuration of its own. **A third-party
import or a second language is a new ruling, not an extension of this one**; a file count is not.

`docs/decisions/` holds the records, `NNNN-<slug>.md`, whose `scope:` is one of `marketplace`, `plugin` or
`tooling`; [ADR 0001](decisions/0001-a-plugin-owned-elsewhere-is-the-whole-repository.md) is the reference
shape.

[`docs/technical-debt.md`](technical-debt.md) holds the debt register, `TD-NN` per row. **It is the
further check this repository declares its own:** a housekeeping sweep evaluates each row's `Due when`
against the tree and reports the ones that now hold. The register states its own entry rules.

## Commands and skills

**A command and a skill are different entry points, not alternatives.** A **skill** is matched from its
`description`, so it suits a procedure reached by intent; a **command** is invoked by name with
`argument-hint` positionals, so side-effecting, parameterized work belongs there — nobody wants a project
generator firing because a sentence sounded relevant. Where a capability wants both, the skill carries the
trigger phrases and hands over; **the procedure stays in one place**.

**The two must not share a name.** Within one plugin the command wins and the skill **silently does not
load** — no error, it is simply absent from the skill listing. Measured 2026-08-22.

## Consumers

A consuming repo registers this marketplace in its own `.claude/settings.json` and enables the plugins
it wants. **That is a declaration, not an install:** since Claude Code 2.1.195 a plugin sourced from
another repository is fetched but stays unloaded until `claude plugin install <plugin>@turbobasic
--scope project` runs once per clone, folder trust notwithstanding.

- **Enabling is plugin-level, never skill-level, so enable narrowly.** A repo that wants one skill takes
  the whole plugin, which is why a plugin groups by workflow role and stays small — one or two per repo,
  not ten, and the skill listing's character budget truncates descriptions once too many are live.
- **A plugin skill answers to `plugin:name`.** The bare name stays the consumer's own copy, so a repo
  whose conventions differ keeps a local skill that wins the short command.

- **Codex gets a plugin's agents by conversion, not by install.** A Codex plugin registers skills only, so
  a consumer generates the agent TOML from the installed plugin with `python3 <plugin root>/scripts/codex_agents.py
  --out ~/.codex/agents`, for the plugins that ship that script. No generated TOML is committed. The script
  keeps a dot-file manifest in the output folder and removes only the files it wrote earlier that no agent produces
  now, so agents a user wrote there stay.

## Agents

An agent file holds a persona's stance; a skill holds a procedure. Five parts, in order: an untitled
stance — what it owns, what it refuses; the conclusion available to it and why its fresh context makes it
available; `## What it measures against`; `## Method`; `## Output`, pointing at the owning skill.

**A read-only agent omits `Edit`, `Write` and `NotebookEdit`** — a speed bump, since it keeps `Bash`.

## Invariants

- **A plugin authored here groups by workflow role, not by tech stack.** A skill that belongs to no role
  is a sign the role set is wrong, not that a plugin needs a grab bag. **A role may span a loop rather
  than a single verb**: `planning` holds authoring, execution and review together, because the personas
  hand work to each other inside one plan and a phase is reviewed before the next one starts. **`stacks`
  is the deliberate
  exception:** its skills answer to a tool, and it is enabled only in the repos holding that tool. A stack
  skill that fits a role goes to that role; a third that fits none retires the exception rather than
  extending it. **`scaffold` is a role** — standing a project up — so a second stack's toolchain joins it
  rather than `stacks`. A plugin owned by another repository is outside this rule: nothing here composed it.
- **A plugin's skill is generic.** The moment it names one consumer's conventions — a label scheme, a
  limit describing their artefacts, a value it should have read off the tree — it belongs in that
  consumer's own `.claude/skills/` instead. **What the skill imposes is part of the shape, and it states
  that outright**: `write-adr`'s 80-line ceiling is the forcing function for its other rules, and the
  directory a record lands in is the skill's own ruling, not a reading of what a repository writes.
  **The test is which way the fact flows** — a path the skill dictates is shape, and fixing it is what
  lets a reader of two repositories find the artefact in one place; a path it must discover is
  convention. **A skill that defers a consumer fact and has no consuming repo goes to
  `~/.claude/skills/`, not into a plugin** — being generic has nowhere to point once there is no caller's
  instruction layer to defer to. A skill that defers nothing is outside that rule: it states a stance
  rather than reading a fact, so it needs no caller and may ship with no consumer, and a repo that
  disagrees shadows it per **Consumers** above.
- **A deferred fact is resolved by observation before declaration.** A skill needing a consumer fact reads
  the artefact that owns it by a command the skill names, then their instruction layer where it states the
  fact, then its own stated default, then asks. **Naming a command is not naming one consumer's convention;
  naming the value is.** The last rung is live rather than theoretical: `write-adr`'s `scope:` vocabulary
  reaches it, having nothing to read in a repository whose first record this is.
- **Generic is not unconditional: a plugin states the substrate it assumes.** `planning` assumes GitHub
  issues and pull requests, so a repo with no remote enables none of it. **A plugin shipping a script
  states its interpreter and every binary it shells out to, in the command's own body** — the manifest
  declares only `hooks`, `mcpServers`, `lspServers` and `monitors`, so what a command shells out to is
  invisible to the host until it fails in a consumer's shell.
- **Every `plugin.json` carries a `version`, and the marketplace entry does not repeat it.** Bump it when
  a change should reach consumers, not on every edit.
- **A plugin whose source is another repository is that repository, never copied in here**, so it stays
  where it is edited: a `url` source over HTTPS at `ref: main`, `strict: false`, naming its skill at
  `./.claude/skills/<name>`, and carrying no `version` so the resolved commit is the version. Not
  `git-subdir`, and not a `github` source — [ADR 0001](decisions/0001-a-plugin-owned-elsewhere-is-the-whole-repository.md)
  rules on why, and an install rather than `mise run ci` is what evidences one.
- **A citation between two plugins here is namespaced `plugin:name`, and makes the cited plugin a
  dependency** — a consumer enabling the citing plugin alone gets a dead citation. A citation hedged
  *where the repo enables it* is optional rather than a dependency. **No pair here carries one**: the two
  plugins that cited each other were merged instead, so a namespaced citation added now declares a
  dependency rather than inheriting one, and a citation inside a plugin stays bare.
- **A fact has one home, and pointers to it never round-trip.**
- **An agent's `tools:` is an allowlist; a skill's `allowed-tools` is not.** An agent that cites a skill
  lists `Skill` or the citation is dead. An unlisted command in a skill still runs, so a prohibition the
  skill relies on is prose in its body.

## Working style

`mise run ci` is the gate; run it before reporting work done — nothing is installed globally.

Claude Code formats belong to the `claude-code-guide` agent; Codex formats belong to Codex's official
plugin documentation. Do not guess a field name.

## Prose

A skill's body is loaded into a live context, so length is a running cost rather than a style
question. Say what the procedure is; do not explain why it exists, restate what a step obviously
does, or narrate what the skill used to be. `git log` owns history.
