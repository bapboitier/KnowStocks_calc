"""Command line: python -m knowledge_stocks [options]   (settings of config.yaml, overridden by the options below)

Examples
  python -m knowledge_stocks                                   # everything in config.yaml
  python -m knowledge_stocks --base FIGARO --years 2010-2022
  python -m knowledge_stocks --base FDI --fdi-direction both
  python -m knowledge_stocks --base CAPITAL --steps aggregate panel   # from matrices already computed
  python -m knowledge_stocks --check-mapping                   # consistency of the correspondence tables, all bases
"""
import argparse
import sys
from pathlib import Path

from . import run
from .config import METRICS_BY_BASE, load_config


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m knowledge_stocks", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", help="settings file (default: config.yaml of the repository)")
    p.add_argument("--base", choices=list(METRICS_BY_BASE))
    p.add_argument("--years", help='e.g. 2015, 2010-2022 or "2010,2015,2020"')
    p.add_argument("--metrics", nargs="+", help="ALL or a list of metrics")
    p.add_argument("--steps", nargs="+", choices=["metrics", "aggregate", "panel", "all"])
    p.add_argument("--rd-unit", choices=["volume", "value"])
    p.add_argument("--dimension", choices=["c_s", "c_s_t"])
    p.add_argument("--techs", nargs="+")
    p.add_argument("--fdi-direction", choices=["outwards", "inwards", "both"])
    p.add_argument("--capital-direct", choices=["flows", "coefficients"])
    p.add_argument("--capital-exio-version", help='EXIOBASE version used with Kbar (default "3.8.2" in config.yaml)')
    p.add_argument("--output", help="output folder (default: paths.output of config.yaml), e.g. output_test to keep the "
                                    "current results")
    p.add_argument("--check-mapping", action="store_true", help="check the correspondence tables and stop")
    a = p.parse_args(argv)

    if a.check_mapping:
        from .mapping import check_mapping
        cfg = load_config(a.config)
        ok = True
        for base in METRICS_BY_BASE:
            for k, v in check_mapping(cfg.paths["mapping"], base).items():
                if v:
                    ok = False
                    print(f"{base:17s} {k:28s} {v}")
        print("mapping: consistent" if ok else "mapping: differences listed above")
        return 0

    metrics = a.metrics[0] if a.metrics == ["ALL"] else a.metrics
    cfg = load_config(a.config, base=a.base, years=a.years, metrics=metrics, steps=a.steps, rd_unit=a.rd_unit,
                      dimension=a.dimension, techs=a.techs, fdi_direction=a.fdi_direction,
                      capital_direct=a.capital_direct, capital_exio_version=a.capital_exio_version)
    if a.output:
        cfg.paths["output"] = Path(a.output).resolve()
    print(f"output folder: {cfg.paths['output']}")
    run(cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
