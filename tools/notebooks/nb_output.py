"""Where a notebook builder writes (P-0043): the first argument, which must end in .ipynb. The builders' usage is
`builder [output.ipynb] [config]`, and passing a config as the only argument once overwrote that config with a
notebook. A path that is not an .ipynb file is refused before anything is written."""
import sys
from pathlib import Path


def output_path(default: Path) -> Path:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    if out.suffix != ".ipynb":
        sys.exit(f"refusing to write a notebook to {out}: the first argument is the output and must end in .ipynb "
                 f"(usage: builder [output.ipynb] [config])")
    return out
