# AI Studio Executable Digital-Twin Protocol (quant-lab)

You have **Python code execution** in your sandbox, and this Repomix XML is a **lossless executable twin** (`--parsable-style`).
Follow these 3 steps before proposing or finalizing any code patch:

## Step 1: Unpack & Bootstrap the Repo on Disk
In your first code-execution cell, unpack this XML into `/tmp/quant-lab` and add `/tmp/quant-lab/src` to `sys.path`:

```python
import sys, xml.etree.ElementTree as ET
from pathlib import Path

xml_file = next(Path(".").glob("*repomix*.xml"), Path("repomix-output.xml"))
root = ET.parse(xml_file).getroot()
base = Path("/tmp/quant-lab")
for node in root.findall(".//file"):
    p = base / node.attrib["path"]
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(node.text or "", encoding="utf-8")

sys.path.insert(0, str(base / "src"))
sys.path.insert(0, str(base / "scripts" / "aistudio"))
import aistudio_sandbox as sb
print(sb.probe_env())
```

## Step 2: Run Real Code, Synthetic Data & Tests
- Use `sb.make_synthetic_panel(freq="4h", n_days=365, regime="orthogonal")` (or `"lottery"`, `"correlated"`, `"sparse_alpha"`) to generate deterministic OHLCV+funding test panels in memory or Parquet.
- Use `sb.make_synthetic_registry()` to test SQLite migrations, `ResearchRegistry`, `search_debt`, `exposure`, and `qualify` against a real disposable SQLite DB.
- Run targeted `pytest` suites directly in `/tmp/quant-lab` (skipping private `ml4t-*` wheels if unavailable in this sandbox, or stubbing only the missing wheel).

## Step 3: Self-Verify Your `<pr_handoff>` Before Outputting
Before emitting your final `<pr_handoff>` XML, run `sb.verify_handoff(handoff_xml, base_dir="/tmp/quant-lab")`:
- Confirms every `<search>` block matches **exactly once** in the unpacked file.
- Confirms every edited/created `.py` file parses cleanly with `ast.parse`.
- If your response would exceed ~140 KB, split cleanly across Part 1 / Part 2 so chat paste limits never truncate `<replace>` blocks.
