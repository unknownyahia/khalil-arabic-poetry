"""Runs that use torch on this workspace's two cores start only when the cores are free (P-0057)."""
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def test_a_torch_run_refuses_to_start_on_a_busy_machine():
    """P-0057 replay: the Fanar trial was started beside two measurement runs on two cores (load about 7) and wrote
    no poem in 28 minutes. It now refuses to start there unless told to share the CPU on one thread."""
    sys.path.insert(0, str(REPO / "tools" / "measurements"))
    from cpu_guard import refuse_if_busy
    with pytest.raises(SystemExit, match="P-0057"):
        refuse_if_busy(7.45, 2, False)
    refuse_if_busy(7.45, 2, True)
    refuse_if_busy(0.3, 2, False)
