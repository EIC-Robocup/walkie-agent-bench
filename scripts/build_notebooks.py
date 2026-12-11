"""notebooks/src/*.py (percent format) -> notebooks/*.ipynb.

Edit the .py files: they diff cleanly. With --run, also execute notebooks 01 and 04 so they ship
with their outputs (02 and 03 need a GPU).

    uv run python scripts/build_notebooks.py [--run]
"""

import re
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

NOTEBOOKS = Path(__file__).resolve().parents[1] / "notebooks"


def convert(source: Path) -> nbformat.NotebookNode:
    cells = []
    for block in re.split(r"^# %%", source.read_text(encoding="utf-8"), flags=re.M)[1:]:
        header, _, body = block.partition("\n")
        if "[markdown]" in header:
            body = re.sub(r"^# ?", "", body, flags=re.M)
            cells.append(nbformat.v4.new_markdown_cell(body.strip()))
        else:
            cells.append(nbformat.v4.new_code_cell(body.strip()))
    for i, cell in enumerate(cells):
        cell["id"] = f"cell-{i}"  # stable ids keep diffs small
    metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                "language_info": {"name": "python"}}
    return nbformat.v4.new_notebook(cells=cells, metadata=metadata)


for source in sorted((NOTEBOOKS / "src").glob("*.py")):
    notebook = convert(source)
    if "--run" in sys.argv and source.stem[:2] in ("01", "04"):
        NotebookClient(notebook, resources={"metadata": {"path": str(NOTEBOOKS)}}).execute()
    nbformat.write(notebook, NOTEBOOKS / f"{source.stem}.ipynb")
    print("wrote", source.stem)
