"""Settings checks and the correspondence tables of mapping/."""
import pytest

from knowledge_stocks.config import METRICS_BY_BASE, REPO_ROOT, load_config, parse_years
from knowledge_stocks.mapping import check_mapping, mapping_file

# differences already known in the ENTICE correspondence tables (see README, section "Known points"); a new difference
# makes the test fail
KNOWN = {
    # every R&D country is a region of these databases: their rest of the world receives no R&D
    ("OECD_ICIO", "regions_base_only"): ["RW"],
    ("Patents_Citation", "regions_base_only"): ["RW"],
}


def test_parse_years():
    assert parse_years("2010-2012") == [2010, 2011, 2012]
    assert parse_years(2015) == [2015]
    assert parse_years([2020, 2010]) == [2010, 2020]


def test_unknown_metric_is_an_error():
    with pytest.raises(ValueError, match="not available"):
        load_config(base="CAPITAL", metrics=["rd_dir_CI"])


def test_years_outside_coverage_are_dropped():
    cfg = load_config(base="CAPITAL", years="2018-2022")
    assert cfg.years == [2018, 2019, 2020] and cfg.warnings


def test_fdi_metrics_follow_direction():
    assert load_config(base="FDI", fdi_direction="inwards").metrics == ["rd_dir_fdips_inwards"]


@pytest.mark.parametrize("base", list(METRICS_BY_BASE))
def test_mapping_files_exist(base):
    for key in ("base_to_common", "rd_to_common", "common_to_final"):
        assert mapping_file(REPO_ROOT / "mapping", base, key).exists()


@pytest.mark.parametrize("base", list(METRICS_BY_BASE))
def test_mapping_targets(base):
    """Targets of base_to_common and rd_to_common: no difference other than the known ones. Patent citations only cover
    the sectors that patent (sectors_rd_only is expected there)."""
    for key, values in check_mapping(REPO_ROOT / "mapping", base).items():
        if base == "Patents_Citation" and key == "sectors_rd_only":
            continue
        assert values == KNOWN.get((base, key), []), f"{base} {key}: {values}"
