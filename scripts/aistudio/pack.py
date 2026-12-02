"""AI-Studio-optimized Repomix packer for quant-lab.

Uses ``repomix --stdin`` with explicit, holdout-safe file selection so it runs
directly inside ``/home/quant/dev/quant-lab`` without globbing permission-restricted
``data/holdout/`` directories, embeds ``aistudio_instructions.md`` + ``aistudio_sandbox.py``,
and optionally Taildrops the output to ``omarchy:``.
"""

from __future__ import annotations

import argparse
import ast
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import NotRequired, TypedDict

FORBIDDEN_SUBSTRINGS = (
    "data/holdout",
    ".sig",
    ".env",
    "registry.db",
    ".git/",
    "__pycache__",
)

MAP_PREFIXES = (
    "AGENTS.md",
    "README.md",
    "pyproject.toml",
    "contracts/",
    "src/warden/",
    "src/warden_ops/",
    "src/warden_evidence/",
)

SANDBOX_SUPPORT_FILES = (
    "scripts/aistudio/aistudio_sandbox.py",
    "scripts/aistudio/aistudio_instructions.md",
    ".repomix/REPO_ATLAS.md",
)

class DomainView(TypedDict):
    mode: str
    seeds: list[str]
    depth: int
    include_src_prefix: NotRequired[tuple[str, ...]]


DOMAIN_VIEWS: dict[str, DomainView] = {
    "core-map": {
        "mode": "map",
        "seeds": [
            "AGENTS.md",
            "CONTEXT-MAP.md",
            ".repomix/REPO_ATLAS.md",
        ],
        "include_src_prefix": ("src/warden/", "src/warden_ops/", "src/warden_evidence/"),
        "depth": 0,
    },
    "gates": {
        "mode": "twin",
        "seeds": [
            "src/warden/gates_v2.py",
            "src/warden/gates.py",
            "src/warden/diagnostics.py",
            "src/warden/engine_sim.py",
            "tests/test_gates_v2_math.py",
        ],
        "depth": 1,
    },
    "data": {
        "mode": "twin",
        "seeds": [
            "src/warden/contracts.py",
            "src/warden/provenance.py",
            "src/warden/resolve.py",
            "src/warden/compile.py",
            "contracts/policy/venue_policy.yaml",
        ],
        "depth": 1,
    },
    "qualification": {
        "mode": "twin",
        "seeds": [
            "src/warden/exposure.py",
            "src/warden/qualify.py",
            "src/warden/provenance.py",
            "src/warden/policy.py",
            "tests/test_pr4_portfolio_qualification.py",
        ],
        "depth": 1,
    },
    "ledger": {
        "mode": "twin",
        "seeds": [
            "src/warden/registry.py",
            "src/warden/search_debt.py",
            "src/warden/research_intent.py",
            "src/warden/novelty.py",
            "src/warden_ops/ledger_maintenance.py",
        ],
        "depth": 1,
    },
    "research": {
        "mode": "twin",
        "seeds": [
            "AGENTS.md",
            "CONTEXT-MAP.md",
            "AGENT_RUNBOOK.md",
            "docs/WORKFLOW.md",
            "src/warden/protocols.py",
            "src/warden/signal_strategies.py",
        ],
        "depth": 0,
    },
}


def _git_ls_files(repo: Path) -> list[str]:
    out = subprocess.check_output(
        ["git", "-C", str(repo), "ls-files"],
        text=True,
    )
    return [line.strip() for line in out.splitlines() if line.strip()]


def _is_safe_path(rel: str) -> bool:
    low = rel.lower()
    if any(bad in low for bad in FORBIDDEN_SUBSTRINGS):
        return False
    return not low.endswith((".db", ".db-wal", ".db-shm", ".parquet", ".sig", ".pem", ".key"))


def _local_import_closure(repo: Path, seeds: list[str], *, depth: int = 1) -> list[str]:
    """Expand local ``warden*`` imports up to ``depth`` hops from seed Python files."""
    src_root = repo / "src"
    visited: set[str] = set()
    frontier = [s for s in seeds if (repo / s).is_file()]

    for _ in range(max(0, depth) + 1):
        next_frontier: list[str] = []
        for rel in frontier:
            if rel in visited:
                continue
            visited.add(rel)
            if not rel.endswith(".py"):
                continue
            try:
                tree = ast.parse((repo / rel).read_text(encoding="utf-8"))
            except SyntaxError:
                continue
            modules: list[str] = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    modules.append(node.module)
            for mod in modules:
                if not mod.startswith("warden"):
                    continue
                parts = mod.split(".")
                cand_file = src_root.joinpath(*parts).with_suffix(".py")
                cand_init = src_root.joinpath(*parts, "__init__.py")
                for cand in (cand_file, cand_init):
                    if cand.is_file():
                        c_rel = cand.relative_to(repo).as_posix()
                        if c_rel not in visited:
                            next_frontier.append(c_rel)
        frontier = next_frontier

    return sorted(visited)


def _select_files(
    repo: Path,
    *,
    mode: str,
    targets: list[str],
    depth: int,
    base_ref: str,
) -> list[str]:
    tracked = set(_git_ls_files(repo))
    selected: set[str] = set()

    if mode == "map":
        if targets:
            selected.update(targets)
        for rel in tracked:
            prefixes = targets if targets else MAP_PREFIXES
            if rel.startswith(tuple(prefixes)) and rel.endswith((".py", ".yaml", ".yml", ".md", ".toml")):
                selected.add(rel)
        if (repo / ".repomix/REPO_ATLAS.md").is_file():
            selected.add(".repomix/REPO_ATLAS.md")
    elif mode == "twin":
        if not targets:
            raise ValueError("--targets is required for --mode twin")
        closed = _local_import_closure(repo, targets, depth=depth)
        selected.update(closed)
        selected.update(targets)
        for sup in SANDBOX_SUPPORT_FILES:
            if (repo / sup).is_file():
                selected.add(sup)
    elif mode == "diff":
        diff_out = subprocess.check_output(
            ["git", "-C", str(repo), "diff", "--name-only", f"{base_ref}..HEAD"],
            text=True,
        )
        changed = [line.strip() for line in diff_out.splitlines() if line.strip()]
        selected.update(p for p in changed if (repo / p).is_file())
        for sup in SANDBOX_SUPPORT_FILES:
            if (repo / sup).is_file():
                selected.add(sup)
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    safe = sorted(p for p in selected if _is_safe_path(p) and (repo / p).is_file())
    if not safe:
        raise RuntimeError("No safe files matched selection.")
    return safe


def _run_in_isolated_worktree(repo: Path, files: list[str], cmd: list[str]) -> subprocess.CompletedProcess[str]:
    """Run ``repomix`` inside an isolated temp git worktree so it never globs data/holdout/."""
    with tempfile.TemporaryDirectory(prefix="repomix_wt_") as tmp_dir:
        wt = Path(tmp_dir) / "repo"
        subprocess.run(
            ["git", "-C", str(repo), "worktree", "add", "--detach", str(wt), "HEAD"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            for rel in files:
                src_f = repo / rel
                dst_f = wt / rel
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_f, dst_f)
            return subprocess.run(
                cmd,
                cwd=str(wt),
                input="\n".join(files) + "\n",
                text=True,
                check=False,
            )
        finally:
            subprocess.run(
                ["git", "-C", str(repo), "worktree", "remove", "--force", str(wt)],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )


def build_skill(
    repo: Path,
    *,
    skill_name: str = "quant-lab-codebase-ref",
    link_agents: bool = True,
) -> Path:
    """Generate a modular Repomix Agent Skill and symlink it for Hermes and Agy."""
    spec = DOMAIN_VIEWS["core-map"]
    seeds = list(spec["seeds"]) + list(spec["include_src_prefix"])  # type: ignore[arg-type]
    files = _select_files(repo, mode="map", targets=seeds, depth=0, base_ref="HEAD")
    skill_dir = (repo / ".agents" / "skills" / skill_name).resolve()
    skill_dir.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "repomix",
        "--stdin",
        "--compress",
        "--skill-generate",
        skill_name,
        "--skill-project-name",
        "quant-lab",
        "--skill-output",
        str(skill_dir),
        "--force",
    ]
    proc = _run_in_isolated_worktree(repo, files, cmd)
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)

    if link_agents:
        home = Path.home()
        for parent in (home / ".hermes" / "skills", home / ".agents" / "skills"):
            if parent.is_dir():
                link = parent / skill_name
                if link.is_symlink() or link.exists():
                    if link.is_symlink():
                        link.unlink()
                    else:
                        shutil.rmtree(link)
                link.symlink_to(skill_dir)
                print(f"Linked skill -> {link}")
    return skill_dir


def build_pack(
    repo: Path,
    *,
    mode: str,
    targets: list[str],
    depth: int,
    base_ref: str,
    out_path: Path,
    token_budget: int | None,
    include_diffs: bool,
    logs_count: int,
) -> Path:
    files = _select_files(repo, mode=mode, targets=targets, depth=depth, base_ref=base_ref)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "repomix",
        "--stdin",
        "--style",
        "xml",
        "--output",
        str(out_path),
        "--include-logs",
        "--include-logs-count",
        str(logs_count),
    ]
    if mode == "map":
        cmd.append("--compress")
    else:
        cmd.append("--parsable-style")

    instr = repo / "scripts/aistudio/aistudio_instructions.md"
    if mode != "map" and instr.is_file():
        cmd.extend(["--instruction-file-path", str(instr)])
    if include_diffs:
        cmd.append("--include-diffs")
    if token_budget is not None:
        cmd.extend(["--token-budget", str(token_budget)])

    proc = _run_in_isolated_worktree(repo, files, cmd)
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)

    if mode != "map":
        ET.parse(out_path)
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI-Studio-optimized Repomix packer")
    parser.add_argument("--repo", default=".", help="Repository root (default: .)")
    parser.add_argument("--mode", choices=("map", "twin", "diff"), default=None)
    parser.add_argument(
        "--view",
        choices=tuple(sorted(DOMAIN_VIEWS)),
        default=None,
        help="Pack a pre-defined domain view (sets --mode and --targets automatically)",
    )
    parser.add_argument("--targets", nargs="*", default=[], help="Seed files for --mode twin")
    parser.add_argument("--depth", type=int, default=1, help="Import closure depth (default: 1)")
    parser.add_argument("--base", default="origin/main~1", help="Base ref for --mode diff")
    parser.add_argument("--token-budget", type=int, default=None, help="Fail if tokens exceed budget")
    parser.add_argument("--include-diffs", action="store_true", help="Include git working diff")
    parser.add_argument("--logs-count", type=int, default=10, help="Git commits to include")
    parser.add_argument(
        "--skill",
        action="store_true",
        help="Generate Repomix Agent Skill (.agents/skills/<name>) and symlink for Hermes & Agy",
    )
    parser.add_argument("--skill-name", default="quant-lab-codebase-ref", help="Generated skill name")
    parser.add_argument("--no-link-agents", action="store_true", help="Skip Hermes/Agy symlinks")
    parser.add_argument("--no-refresh-atlas", action="store_true", help="Skip refreshing .repomix/REPO_ATLAS.md")
    parser.add_argument("-o", "--output", default=None, help="Output XML path")
    parser.add_argument(
        "--taildrop",
        nargs="?",
        const="omarchy:",
        default=None,
        help="Optional Tailscale peer to send output to (default: omarchy:)",
    )
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    if not args.no_refresh_atlas:
        from build_atlas import build_atlas

        build_atlas(repo=repo, out_path=repo / ".repomix" / "REPO_ATLAS.md")

    if args.skill:
        skill_dir = build_skill(
            repo,
            skill_name=args.skill_name,
            link_agents=not args.no_link_agents,
        )
        print(f"Skill ready: {skill_dir}")
        if not args.mode and not args.view:
            return 0

    mode = args.mode
    targets = list(args.targets)
    depth = args.depth
    if args.view:
        spec = DOMAIN_VIEWS[args.view]
        mode = str(spec["mode"])
        seeds = list(spec["seeds"])  # type: ignore[arg-type]
        if "include_src_prefix" in spec:
            seeds.extend(spec["include_src_prefix"])  # type: ignore[arg-type]
        targets = seeds + targets
        depth = int(spec["depth"])  # type: ignore[arg-type]
    if not mode:
        parser.error("Either --mode, --view, or --skill is required")
    if not args.output:
        parser.error("-o/--output is required when packing XML")

    out_path = Path(args.output).resolve()
    built = build_pack(
        repo,
        mode=mode,
        targets=targets,
        depth=depth,
        base_ref=args.base,
        out_path=out_path,
        token_budget=args.token_budget,
        include_diffs=args.include_diffs,
        logs_count=args.logs_count,
    )
    print(f"XML verified: {built} ({built.stat().st_size} bytes)")
    if args.taildrop:
        subprocess.run(["tailscale", "file", "cp", str(built), args.taildrop], check=True)
        print(f"Taildropped to {args.taildrop}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
