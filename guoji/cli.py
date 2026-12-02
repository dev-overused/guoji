"""Command line interface for guoji."""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .agents import AGENTS, Agent, by_id, parse_ids
from .changes import scan
from .diffing import build_patch
from .errors import GuojiError
from .fsutil import force_rmtree
from .paths import Config, Layout, ensure_gitignore, load_config
from .restore import discard
from .snapshot import read_manifest, start
from .ui import Style, color_enabled, format_changes

PROMPT = "  [a] apply / [d] discard / [q] cancel: "


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="guoji",
        description="Sandbox for AI agents: snapshot the project and roll changes back.",
    )
    parser.add_argument("--version", action="version", version=f"guoji {__version__}")
    parser.add_argument("--root", help="Project directory (default: current directory)")
    parser.add_argument("--no-color", action="store_true", help="Disable colors")

    sub = parser.add_subparsers(dest="command", metavar="<command>")

    start_parser = sub.add_parser(
        "start", help="Start the sandbox: snapshot the current project state"
    )
    start_parser.add_argument(
        "--force", action="store_true", help="Overwrite the existing snapshot"
    )
    start_parser.set_defaults(handler=cmd_start)

    status_parser = sub.add_parser("status", help="Show sandbox status")
    status_parser.set_defaults(handler=cmd_status)

    diff_parser = sub.add_parser("diff", help="Show changes since the snapshot")
    diff_parser.add_argument(
        "--name-only", action="store_true", help="Only list files, no diff"
    )
    diff_parser.add_argument("--max-lines", type=int, default=400, help="Maximum diff lines")
    diff_parser.set_defaults(handler=cmd_diff)

    restore_parser = sub.add_parser(
        "restore", help="Leave the sandbox: apply or discard changes"
    )
    decision = restore_parser.add_mutually_exclusive_group()
    decision.add_argument(
        "--apply", action="store_true", help="Keep changes and remove the sandbox"
    )
    decision.add_argument(
        "--discard", action="store_true", help="Restore the snapshot and remove the sandbox"
    )
    restore_parser.add_argument(
        "--yes", action="store_true", help="Do not ask for confirmation"
    )
    restore_parser.add_argument(
        "--dry-run", action="store_true", help="Only show the plan"
    )
    restore_parser.add_argument("--max-lines", type=int, default=400, help="Maximum diff lines")
    restore_parser.set_defaults(handler=cmd_restore)

    init_parser = sub.add_parser(
        "init", help="Set up guoji for OpenCode, Claude Code, or Codex"
    )
    init_parser.add_argument(
        "--agent",
        action="append",
        metavar="ID",
        help="opencode, claude, codex (repeat or comma-separate)",
    )
    init_parser.add_argument(
        "--all", dest="all_", action="store_true", help="All three agents"
    )
    init_parser.add_argument(
        "--global", dest="global_", action="store_true", help="Install for the current user"
    )
    init_parser.add_argument("--force", action="store_true", help="Overwrite the file")
    init_parser.set_defaults(handler=cmd_init)

    install_parser = sub.add_parser(
        "install", help="Install /guoji into OpenCode (same as init --agent opencode)"
    )
    install_parser.add_argument(
        "--global", dest="global_", action="store_true", help="Install into personal commands"
    )
    install_parser.add_argument("--force", action="store_true", help="Overwrite the file")
    install_parser.set_defaults(handler=cmd_install)

    return parser


def _context(args: argparse.Namespace) -> tuple[Layout, Config]:
    layout = Layout.discover(args.root)
    return layout, load_config(layout)


def _style(args: argparse.Namespace) -> Style:
    return Style(color_enabled(no_color=getattr(args, "no_color", False)))


def cmd_start(args: argparse.Namespace) -> int:
    layout, config = _context(args)
    style = _style(args)
    added = False
    if args.force or not layout.sandbox.exists():
        added = ensure_gitignore(layout)
    manifest = start(layout, config, force=args.force)

    print(style.green("Sandbox started."))
    print(f"  project:   {layout.root}")
    print(f"  snapshot:  {layout.sandbox}")
    print(f"  files:     {len(manifest['files'])}")
    print(f"  ignore:    {', '.join(config.ignore)}")
    if added:
        print(style.green("Added `.guoji/` to .gitignore."))
    else:
        _gitignore_hint(layout, style)
    print(style.dim("Work as usual. When done, run /guoji restore."))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    layout, config = _context(args)
    style = _style(args)
    manifest = read_manifest(layout)
    changes = scan(layout, config, manifest)

    print(style.bold("guoji status"))
    print(f"  project:  {layout.root}")
    print(f"  created:  {manifest.get('created_at', '?')}")
    print(f"  files:    {len(manifest['files'])}")
    print(format_changes(changes, style))
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    layout, config = _context(args)
    style = _style(args)
    manifest = read_manifest(layout)
    changes = scan(layout, config, manifest)

    print(format_changes(changes, style))
    if changes.is_empty() or args.name_only:
        return 0

    patch = build_patch(layout, changes, max_lines=args.max_lines)
    if patch:
        print()
        print(patch)
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    layout, config = _context(args)
    style = _style(args)
    manifest = read_manifest(layout)
    changes = scan(layout, config, manifest)

    print(style.bold("guoji restore"))
    print(format_changes(changes, style))

    if changes.is_empty():
        if args.dry_run:
            return 0
        force_rmtree(layout.sandbox)
        print(style.green("No changes - sandbox closed."))
        return 0

    patch = build_patch(layout, changes, max_lines=args.max_lines)
    if patch:
        print()
        print(patch)
        print()

    if args.dry_run:
        print(style.dim("(dry-run) Files were not touched, sandbox kept."))
        return 0

    decision = _decide(args, style)
    if decision == "pending":
        return 2
    if decision is None:
        print("Cancelled, sandbox kept.")
        return 0

    if decision == "apply":
        force_rmtree(layout.sandbox)
        print(style.green("Changes kept in the project, sandbox closed."))
    else:
        report = discard(layout, changes)
        print(
            style.green(
                f"Rollback complete: restored {report.restored}, "
                f"removed {report.removed}. Sandbox closed."
            )
        )
    return 0


def _decide(args: argparse.Namespace, style: Style) -> str | None:
    """Return "apply", "discard", "pending" or None when the user cancels."""

    if args.apply:
        return "apply"
    if args.discard:
        return "discard"
    if args.yes:
        raise GuojiError("--yes requires --apply or --discard")

    if not sys.stdin.isatty():
        print(
            "A decision is required: run `guoji restore --apply` "
            "or `guoji restore --discard`.",
            file=sys.stderr,
        )
        return "pending"

    while True:
        try:
            answer = input("What should we do with the changes?\n" + PROMPT).strip().lower()
        except EOFError:
            return None
        if answer in ("a", "apply", "y", "yes"):
            return "apply"
        if answer in ("d", "discard", "n", "no"):
            return "discard"
        if answer in ("q", "quit", "c", "cancel", ""):
            return None
        print(style.dim("Type a, d, or q."))


def cmd_init(args: argparse.Namespace) -> int:
    layout = Layout.discover(args.root)
    style = _style(args)

    selected = _select_agents(args, layout, style)
    if selected is None:
        print(
            "Specify an agent: `guoji init --agent opencode|claude|codex` "
            "(comma-separated) or run without flags in a terminal.",
            file=sys.stderr,
        )
        return 2

    chosen, global_ = selected
    status = _install_agents(chosen, layout, global_, args.force, style)
    if status == 0:
        print()
        print(style.dim("Next: /guoji starts a sandbox, /guoji restore leaves it."))
        _ensure_gitignore(layout, style)
    return status


def cmd_install(args: argparse.Namespace) -> int:
    layout = Layout.discover(args.root)
    style = _style(args)
    agent = by_id("opencode")
    assert agent is not None
    return _install_agents(
        [agent], layout, bool(getattr(args, "global_", False)), args.force, style
    )


def _select_agents(
    args: argparse.Namespace, layout: Layout, style: Style
) -> tuple[list[Agent], bool] | None:
    if getattr(args, "all_", False):
        return list(AGENTS), bool(getattr(args, "global_", False))

    raw = getattr(args, "agent", None) or []
    if raw:
        parsed = parse_ids(",".join(raw))
        if parsed is None:
            raise GuojiError("unknown agent. Available: opencode, claude, codex")
        return parsed, bool(getattr(args, "global_", False))

    if not sys.stdin.isatty():
        return None
    return _wizard(layout, style)


def _wizard(layout: Layout, style: Style) -> tuple[list[Agent], bool] | None:
    detected = [agent for agent in AGENTS if (layout.root / agent.project_path[0]).exists()]
    default = detected or [AGENTS[0]]

    print(style.bold("Which agent(s) should I set up?"))
    for index, agent in enumerate(AGENTS, start=1):
        target = agent.target(layout.root, False)
        shown = target.relative_to(layout.root).as_posix()
        mark = style.green(" (detected)") if agent in detected else ""
        print(f"  {index}) {agent.title:<12} {shown}{mark}")

    default_names = ", ".join(agent.id for agent in default)
    while True:
        try:
            raw = input(f"Selection [1,2,3, a=all] (Enter - {default_names}): ").strip()
        except EOFError:
            return None
        if raw in ("", "d"):
            chosen = default
            break
        if raw.lower() in ("a", "all"):
            chosen = list(AGENTS)
            break
        chosen = _parse_menu(raw)
        if chosen:
            break
        print(style.dim("Could not parse the selection, try again."))

    try:
        scope = input(
            "Install for the project or globally? [p] project / [g] global (Enter - project): "
        ).strip().lower()
    except EOFError:
        return None
    return chosen, scope in ("g", "global")


def _parse_menu(raw: str) -> list[Agent] | None:
    chosen = []
    for token in raw.replace(",", " ").split():
        if token.isdigit() and 1 <= int(token) <= len(AGENTS):
            agent = AGENTS[int(token) - 1]
            if agent not in chosen:
                chosen.append(agent)
            continue
        agent = by_id(token)
        if agent is None:
            return None
        if agent not in chosen:
            chosen.append(agent)
    return chosen or None


def _install_agents(
    chosen: list[Agent], layout: Layout, global_: bool, force: bool, style: Style
) -> int:
    status = 0
    for agent in chosen:
        target = agent.target(layout.root, global_)
        text = agent.render()

        if target.exists() and not force:
            try:
                current = target.read_text(encoding="utf-8")
            except OSError:
                current = None
            if current == text:
                print(f"{agent.title}: {target} - already installed")
                continue
            print(style.yellow(f"{agent.title}: file already exists - {target}"))
            print(style.dim("  use --force to overwrite"))
            status = 1
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        print(style.green(f"{agent.title}: installed - {target}"))
    return status


def _ensure_gitignore(layout: Layout, style: Style) -> None:
    if ensure_gitignore(layout):
        print(style.green("Added `.guoji/` to .gitignore."))
    else:
        _gitignore_hint(layout, style)


def _gitignore_hint(layout: Layout, style: Style) -> None:
    path = layout.root / ".gitignore"
    if not path.is_file():
        return
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    if any(line.strip().rstrip("/") == ".guoji" for line in text.splitlines()):
        return
    print(style.dim("Tip: add `.guoji/` to .gitignore so the snapshot never lands in git."))


def _enable_ansi() -> None:
    if os.name != "nt":
        return
    try:
        os.system("")
    except OSError:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        arguments = ["start"]

    args = parser.parse_args(arguments)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 1

    _enable_ansi()
    try:
        return int(args.handler(args) or 0)
    except GuojiError as exc:
        print(f"guoji: {exc}", file=sys.stderr)
        return exc.exit_code
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130
