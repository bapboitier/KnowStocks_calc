"""KnowStocks_calc: knowledge stocks received by country-sectors through intermediate inputs, capital, FDI and patent
citations, from R&D stocks and linkage databases.

    from knowledge_stocks import load_config, run
    cfg = load_config()                 # config.yaml
    cfg.base = "CAPITAL"                # settings can be changed on the fly
    results = run(cfg)                  # steps of cfg.steps: metrics, aggregate, panel
"""
from .config import Config, load_config

__all__ = ["Config", "load_config", "run"]
__version__ = "1.0.0"


def run(cfg: Config | None = None, steps=None, save: bool = True) -> dict:
    """Runs the steps of cfg.steps (or `steps`) and returns {step: result}."""
    from .aggregate import run_aggregate
    from .blocks import run_panel
    from .pipeline import run_metrics

    cfg = cfg or load_config()
    steps = list(steps or cfg.steps)
    out = {}
    if "metrics" in steps:
        out["metrics"] = run_metrics(cfg, save=save)
    if "aggregate" in steps:
        out["aggregate"] = run_aggregate(cfg)
    if "panel" in steps:
        out["panel"] = run_panel(cfg)
    return out
