from pathlib import Path
import pytest
from wonderverse.config import load_config, ConfigurationError

ROOT=Path(__file__).resolve().parents[1]
def test_repository_configuration_loads():
    cfg=load_config(ROOT)
    assert cfg.settings["system"]["monthly_budget_usd"] == 0
    assert cfg.providers["policy"]["free_only"] is True

def test_missing_config_fails_closed(tmp_path):
    with pytest.raises(ConfigurationError):
        load_config(tmp_path)
