"""A guard for runs that use torch on this workspace's few cores (P-0057)."""


def refuse_if_busy(load: float, cpus: int, share: bool) -> None:
    """Torch's threads spin when other work holds the cores: beside two measurement runs on two cores, a Fanar run
    wrote no poem in 28 minutes (P-0057). Start only on an idle machine, or with --share-cpu on one thread."""
    if load > cpus - 0.5 and not share:
        raise SystemExit(f"refused: load average {load:.1f} on {cpus} cores; wait for the other work to finish, "
                         f"or pass --share-cpu to run on one thread (P-0057)")
