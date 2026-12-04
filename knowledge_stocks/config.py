"""Settings of a run: read from config.yaml, checked, and turned into the paths used by the other modules."""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = REPO_ROOT / "config.yaml"

# metrics available for each database, in the order they are computed
METRICS_BY_BASE = {
    "EXIOBASE": ["rd_embod_CI", "rd_imp_CI", "rd_dir_CI", "rd_tot_CI", "z_CI"],
    "FIGARO": ["rd_embod_CI", "rd_imp_CI", "rd_dir_CI", "rd_tot_CI", "z_CI"],
    "OECD_ICIO": ["rd_embod_CI", "rd_imp_CI", "rd_dir_CI", "rd_tot_CI", "z_CI"],
    "GTAP": ["rd_embod_CI", "rd_imp_CI", "rd_dir_CI", "rd_tot_CI", "z_CI"],
    "CAPITAL": ["rd_embod_CAPITAL", "rd_dir_CAPITAL", "rd_embod_investment_CAPITAL"],
    "FDI": ["rd_dir_fdips", "rd_dir_fdips_inwards"],
    "Patents_Citation": ["rd_dir_cit"],
}
MRIO_BASES = ("EXIOBASE", "FIGARO", "OECD_ICIO", "GTAP", "CAPITAL")   # bases parsed with mario (CAPITAL = EXIOBASE + Kbar)

# years covered by each database (the R&D stocks cover 1995-2022 in c_s, 2000-2021 in c_s_t)
BASE_YEARS = {
    "EXIOBASE": (1995, 2022), "FIGARO": (2010, 2022), "OECD_ICIO": (1995, 2022), "GTAP": (1995, 2022),
    "CAPITAL": (1995, 2020), "FDI": (1995, 2022), "Patents_Citation": (1995, 2022),
}
# FDI and patent citations have static weights (one FDI cross-section; citing cohorts 2012-2017 and 2018-2023): they are
# applied to the R&D stocks of every year, as in ENTICE_estimation
FDI_METRICS = {"outwards": ["rd_dir_fdips"], "inwards": ["rd_dir_fdips_inwards"],
               "both": ["rd_dir_fdips", "rd_dir_fdips_inwards"]}
STEPS = ("metrics", "aggregate", "panel")


def parse_years(value) -> list[int]:
    """1995-2022 / 2015 / [2010, 2015] / "2010, 2015" -> sorted list of years."""
    if isinstance(value, int):
        return [value]
    if isinstance(value, (list, tuple)):
        return sorted({int(v) for v in value})
    text = str(value).strip()
    m = re.fullmatch(r"(\d{4})\s*-\s*(\d{4})", text)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return list(range(min(a, b), max(a, b) + 1))
    return sorted({int(v) for v in re.split(r"[,\s]+", text) if v})


def tech_specs(techs) -> dict[str, list[str]]:
    """techs (list of codes / patterns, or {name: [codes]}) -> {folder label: [patterns]}."""
    if isinstance(techs, dict):
        specs = {k: ([v] if isinstance(v, str) else list(v)) for k, v in techs.items()}
    else:
        specs = {t: [t] for t in techs}
    return {re.sub(r"[^A-Za-z0-9_+-]+", "x", str(k)): v for k, v in specs.items()}


@dataclass
class Config:
    base: str
    years: list[int]
    metrics: list[str]
    steps: list[str]
    rd_unit: str
    dimension: str
    techs: dict[str, list[str]]
    rd_stock: dict
    exio_version: str
    capital_exio_version: str
    capital_direct: str
    kbar_delete_after_use: bool
    fdi_direction: str
    fdi_exclude_domestic: bool
    output_type: tuple[str, ...]
    paths: dict[str, Path]
    raw_files: dict[str, str]
    source: Path | None = None
    warnings: list[str] = field(default_factory=list)

    # ---------------------------------------------------------------- derived names and folders
    @property
    def run_root(self) -> str:
        """SRDQ_c_s, SRDV_c_s_t ... (R&D unit and dimension of the run)."""
        return ("SRDV" if self.rd_unit == "value" else "SRDQ") + f"_{self.dimension}"

    @property
    def tech_labels(self) -> list[str | None]:
        return list(self.techs) if self.dimension == "c_s_t" else [None]

    def matrices_dir(self, tech: str | None = None, base: str | None = None) -> Path:
        """output/matrices/<run>[/<tech>]/<BASE>/ : one output_loop_<BASE>_<year>/ folder per year inside."""
        base = base or self.base
        run = self.run_root if tech is None else f"{self.run_root}/{tech}"
        return self.paths["output"] / "matrices" / run / base

    def year_dir(self, year: int, tech: str | None = None, base: str | None = None) -> Path:
        base = base or self.base
        return self.matrices_dir(tech, base) / f"output_loop_{base}_{year}"

    def trade_dir(self, tech: str | None = None, base: str | None = None) -> Path:
        """Folder of the exports / imports / production tables (all years as columns)."""
        base = base or self.base
        return self.matrices_dir(tech, base) / f"output_loop_{base}"

    def panel_file(self, tech: str | None = None, base: str | None = None) -> Path:
        base = base or self.base
        run = self.run_root if tech is None else f"{self.run_root}/{tech}"
        return self.paths["output"] / "know_panels" / run / f"panel_estimation_{base}.csv"

    def raw(self, key: str, **fmt) -> Path:
        return self.paths["raw"] / self.raw_files[key].format(base=self.base, **fmt)

    def copy(self, **changes) -> "Config":
        new = copy.deepcopy(self)
        for k, v in changes.items():
            setattr(new, k, v)
        return new


def _resolve(path: str, root: Path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else (root / p).resolve()


def load_config(path: str | Path | None = None, **overrides) -> Config:
    """Reads config.yaml (or `path`), applies `overrides` (same keys as the file) and checks the values."""
    path = Path(path) if path else DEFAULT_CONFIG
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    for k, v in overrides.items():
        if v is not None:
            raw[k] = v
    return build_config(raw, root=path.resolve().parent, source=path)


def build_config(raw: dict, root: Path = REPO_ROOT, source: Path | None = None) -> Config:
    base = raw["base"]
    if base not in METRICS_BY_BASE:
        raise ValueError(f"base must be one of {list(METRICS_BY_BASE)}, got {base!r}")

    rd_unit, dimension = raw.get("rd_unit", "volume"), raw.get("dimension", "c_s")
    if rd_unit not in ("volume", "value"):
        raise ValueError(f"rd_unit must be 'volume' or 'value', got {rd_unit!r}")
    if dimension not in ("c_s", "c_s_t"):
        raise ValueError(f"dimension must be 'c_s' or 'c_s_t', got {dimension!r}")

    fdi_direction = raw.get("fdi_direction", "both")
    if fdi_direction not in FDI_METRICS:
        raise ValueError(f"fdi_direction must be 'outwards', 'inwards' or 'both', got {fdi_direction!r}")
    capital_direct = raw.get("capital_direct", "flows")
    if capital_direct not in ("flows", "coefficients"):
        raise ValueError(f"capital_direct must be 'flows' or 'coefficients', got {capital_direct!r}")

    available = FDI_METRICS[fdi_direction] if base == "FDI" else METRICS_BY_BASE[base]
    metrics = raw.get("metrics", "ALL")
    if metrics in ("ALL", None):
        metrics = list(available)
    else:
        metrics = [metrics] if isinstance(metrics, str) else list(metrics)
        unknown = [m for m in metrics if m not in available]
        if unknown:   # an explicit error instead of a run that writes nothing
            raise ValueError(f"metrics {unknown} are not available for base {base} "
                             f"(available: {available}{', see fdi_direction' if base == 'FDI' else ''})")

    steps = raw.get("steps", list(STEPS))
    steps = [steps] if isinstance(steps, str) else list(steps)
    if "all" in steps:
        steps = list(STEPS)
    bad = [s for s in steps if s not in STEPS]
    if bad:
        raise ValueError(f"unknown steps {bad}; choose among {STEPS} or 'all'")

    output_type = raw.get("output_type", ["matrix", "vector"])
    output_type = (output_type,) if isinstance(output_type, str) else tuple(output_type)
    if not output_type or not set(output_type) <= {"matrix", "vector"}:
        raise ValueError(f"output_type must be matrix, vector or both, got {output_type!r}")

    warnings = []
    years = parse_years(raw["years"])
    y_min, y_max = BASE_YEARS[base]
    if dimension == "c_s_t":
        y_min, y_max = max(y_min, 2000), min(y_max, 2021)
    out = [y for y in years if not y_min <= y <= y_max]
    if out:
        warnings.append(f"years outside the coverage of {base} ({y_min}-{y_max}) skipped: {out}")
        years = [y for y in years if y_min <= y <= y_max]
    if not years:
        raise ValueError(f"no year left for {base} (coverage {y_min}-{y_max})")

    rd_stock = {"first_year": 1995, "last_year": 2022, "depreciation": 0.15, "max_growth": 0.10}
    rd_stock.update(raw.get("rd_stock") or {})

    paths = {k: _resolve(v, root) for k, v in raw.get("paths", {}).items()}
    for k, v in {"rd": "input/R&D", "raw": "input/raw", "mapping": "mapping", "output": "output"}.items():
        paths.setdefault(k, _resolve(v, root))

    cfg = Config(
        base=base, years=years, metrics=metrics, steps=steps, rd_unit=rd_unit, dimension=dimension,
        techs=tech_specs(raw.get("techs") or []) if dimension == "c_s_t" else {},
        rd_stock=rd_stock, exio_version=str(raw.get("exio_version", "3.11.2")),
        capital_exio_version=str(raw.get("capital_exio_version", "3.8.2")), capital_direct=capital_direct,
        kbar_delete_after_use=bool(raw.get("kbar_delete_after_use", True)), fdi_direction=fdi_direction,
        fdi_exclude_domestic=bool(raw.get("fdi_exclude_domestic", True)),
        output_type=output_type, paths=paths,
        raw_files=dict(raw.get("raw_files") or {}), source=source, warnings=warnings,
    )
    if dimension == "c_s_t" and not cfg.techs:
        raise ValueError("dimension c_s_t needs at least one technology in techs")
    return cfg
