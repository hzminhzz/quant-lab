# Python static verification

## Canonical engineering loop

Use the isolated checkout and its frozen uv development environment:

```bash
uv sync --frozen
uv run --frozen ruff check --select E9,F63,F7,F82 src scripts tests strategies
uv run --frozen ty check
# After reviewed protected source/configuration changes:
uv run --frozen warden generate-manifest --maintenance
uv run --frozen python -m warden_ops.verification --fast
uv run --frozen pytest -q -o addopts= tests/test_ty_contracts.py
```

The fast command is the existing appliance engineering preflight. It checks installed
imports/source bytes and lock versions, protected manifest/AST, fatal Ruff rules, ty,
and complete test collection. Full release acceptance remains the existing
`warden appliance verify` workflow over an exact clean candidate, isolated source,
fixed full-suite inventory and the two existing serial witnesses. A fast pass is
not a full release receipt or activation authority.

Ruff's pre-existing fatal-rule gate is preserved. This migration does not introduce
repository-wide formatting changes to historical source.

## Coverage and execution evidence

ty 1.0.0 is pinned in the uv development group. Its target language is Python 3.12,
the project's minimum supported version; the package range remains >=3.12,<3.15.
No pre-existing locked production package version was intentionally changed.

Every owned Python source/stub under `src`, `scripts`, `tests` and `strategies`
is checked, including Warden operations/evidence, ML4T boundaries, compute and MCP
adapters, both strategy templates, fixture helpers and tests. The migration
inventory has 217 files. There are no configuration exclusions. Git metadata
regression tests ensure every tracked Python file belongs to those positive roots.

The native gate independently enumerates only those roots, invokes the same
interpreter's `python -m ty`, verifies version 1.0.0 and requires a positive indexed
count equal to the inventory. It records the count and SHA-256 of the sorted path
list in `fast_checks.ty`. Nonzero checker status, warnings, absent output, zero
scope and narrowed scope refuse verification. Inherited `TY_*` settings are
cleared. Explicit search paths preserve standalone script imports, including the
sibling `scripts/aistudio/build_atlas.py` module.

No data, registry or sealed directory participates in scope discovery. This is
development tooling; it never invokes a research campaign or data-acquisition script.

## What is and is not established

The checked diagnostic fixtures prove rejection of incorrect arguments and returns,
unsafe optional use, incompatible protocols, invalid assignments, missing attributes,
invalid dataclass/TypedDict fields and invalid Pydantic field assignments.
Unannotated bodies are checked. Old `type: ignore` comments cannot silence ty;
blanket `ty: ignore` comments are errors.

ty 1.0.0 does not require function annotations and does not infer unannotated returns
by default. It accepts a generic Pydantic BaseModel's permissive constructor; Pydantic
runtime validation remains mandatory. Both limitations are executable regressions,
not claims of static guarantees. Quant-Lab had no prior strict mypy/Pyright gate to
replace or weaken.

The only new suppressions are line-specific negative fixtures:

| File | Diagnostic | Why retained |
|---|---|---|
| tests/test_experiment_spec_schema.py | invalid-assignment | A frozen model mutation must raise at runtime. |
| tests/test_spec109_i_resolve_data.py | invalid-assignment | A frozen DataRequirement mutation must raise at runtime. |
| tests/test_spec109_j_compile_sandbox.py | unknown-argument | Caller-supplied policy injection must raise TypeError. |

No suppressions hide production errors. Optional statistics/timestamps are narrowed
or rejected without fabricated values. Policy-bearing dataclasses use `replace`;
generator, callback and request interfaces reflect actual callers. CLI read-only
dispatch retains its read-only registry. Financial formulas, fees, gate thresholds,
PIT fences, approval requirements and scientific qualification remain owned by the
existing runtime and behavioral tests.

## Recorded migration checkpoint

At the pre-commit checkpoint, ty/fatal Ruff and the native preflight passed;
the preflight checked 217 files and collected 1,020 tests. Focused checker,
preflight, control, MCP, signal, fence and compute tests passed 70/70.
The PR and immutable native acceptance receipt carry the final exact-SHA
full-suite result. See [execution checkpoint](ASTRAL-NATIVE-TY-20261202.md)
for the cross-repository continuation state.
