from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    product_cache_seconds: int = int(os.getenv("PRODUCT_CACHE_SECONDS", "60"))
    p2_risk_dir: str = os.getenv(
        "P2_RISK_DIR",
        str(PROJECT_ROOT.parent / "vastra-ml-p2" / "out" / "risk_lists"),
    )


settings = Settings()