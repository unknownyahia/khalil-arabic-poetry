"""python -m arabic_poetry.studio [--host 127.0.0.1] [--port 8765] [--config ...] [--profile ...]

Run from the repository root, in an environment from tools/studio/requirements-studio.txt with CAMeL Tools' data
installed (see the README). The first start downloads the model (about 3.2 GB) and checks it against its pinned
digests; later starts read it from the Hugging Face cache. It also fetches CATT's diacritizer (72 MB, D-0040) into
the folder configs/external/catt-eo.yaml names, checked by digest.
"""
import argparse
import sys
from pathlib import Path

import yaml


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m arabic_poetry.studio", description="Khalīl studio: write and weigh a poem")
    ap.add_argument("--host", default="127.0.0.1", help="address to listen on (default: this computer only)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--config", default="configs/external/fanar-2-diwan.yaml")
    ap.add_argument("--profile", default="configs/verification/personal-two-meter.yaml")
    ap.add_argument("--prime-bank", default=None, help="real first bayts (D-0044); default ~/.cache/khalil/prime-bank.json")
    args = ap.parse_args(argv)
    for path in (args.config, args.profile):
        if not Path(path).is_file():
            print(f"{path} not found: run from the repository root, or pass --config and --profile", file=sys.stderr)
            return 2
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    profile_cfg = yaml.safe_load(Path(args.profile).read_text(encoding="utf-8"))

    import torch
    from ..generation import fanar
    from ..verification.camel import CamelMLE
    from .app import Studio, serve
    device = "cuda" if torch.cuda.is_available() else "cpu"
    provider = CamelMLE(top=profile_cfg["search"]["retrieval_bound"])
    if profile_cfg.get("diacritizer"):                        # D-0040: CATT's reading beside CAMeL's
        from ..verification import diacritizer as D
        dcfg = yaml.safe_load(Path(profile_cfg["diacritizer"]).read_text(encoding="utf-8"))
        try:
            D.check_files(dcfg, D.folder_of(dcfg))
        except RuntimeError:
            print(f"fetching {dcfg['name']} into {D.folder_of(dcfg)} (about 72 MB, checked by digest)")
            D.fetch(dcfg)
        provider = D.WithDiacritizer(provider, D.CattEO(dcfg), dcfg["name"])
    from ..generation import primes
    bank = primes.load_bank(args.prime_bank)
    if bank is None:
        print("no prime bank: poems start without a real bayt (D-0044; build one with tools/corpus/build_prime_bank.py)")
    studio = Studio(cfg, profile_cfg, lambda: fanar.load_pinned(cfg, device), provider, device, bank)
    server = serve(studio, args.host, args.port)
    print(f"Khalīl studio: http://{args.host}:{server.server_address[1]}/  (loading the model; Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
