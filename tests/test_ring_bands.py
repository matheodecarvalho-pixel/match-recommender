"""The ring colour bands are tunable numbers, so they live in each config and must make sense."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_ring_bands_are_in_every_config_and_ordered_below_recommended():
    for path in ("config/scoring.json", "nba/config/scoring.json", "nfl/config/scoring.json"):
        cfg = json.loads((ROOT / path).read_text(encoding="utf-8"))
        b = cfg["ring_bands"]
        rec = cfg["must_watch"].get("recommended_threshold", cfg.get("recommended_threshold"))
        assert 0 < b["dark_orange_from"] < b["orange_from"] < b["yellow_from"] < rec <= 100, path
