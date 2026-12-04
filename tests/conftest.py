"""Small synthetic economy used by the tests: 2 regions (FR, DE) x 2 sectors (C, G), mario layout (Region, Level, Item)."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

REGIONS, SECTORS = ["FR", "DE"], ["C", "G"]


@pytest.fixture
def idx():
    return pd.MultiIndex.from_product([REGIONS, ["Sector"], SECTORS], names=["Region", "Level", "Item"])


@pytest.fixture
def economy(idx):
    """Z, x, A, L, Kbar and an R&D stock S, with e = S / x."""
    Z = pd.DataFrame([[10, 5, 4, 1],
                      [2, 8, 1, 3],
                      [6, 2, 12, 4],
                      [1, 4, 3, 9]], index=idx, columns=idx, dtype=float)
    x = pd.Series([100, 80, 120, 90], index=idx, dtype=float)
    A = Z.div(x, axis=1)
    L = pd.DataFrame(np.linalg.inv(np.eye(4) - A.values), index=idx, columns=idx)
    Kbar = pd.DataFrame([[3, 1, 2, 0],
                         [0, 1, 0, 1],
                         [2, 0, 4, 1],
                         [0, 1, 0, 2]], index=idx, columns=idx, dtype=float)
    S = pd.Series([50, 5, 80, 4], index=idx, dtype=float)
    e = S / x
    db = SimpleNamespace(z=A, X=x.to_frame("production"), Z=Z)
    ext = SimpleNamespace(e=e.to_frame("R&D_stock").T, w=L, Z=Z)
    return SimpleNamespace(Z=Z, x=x, A=A, L=L, Kbar=Kbar, S=S, e=e, db=db, ext=ext)


@pytest.fixture
def stock():
    """R&D stock by year (rows) and (Region, Sector) (columns)."""
    cols = pd.MultiIndex.from_product([REGIONS, SECTORS], names=["Region", "Sector"])
    return pd.DataFrame([[50, 5, 80, 4]], index=[2015], columns=cols, dtype=float)
