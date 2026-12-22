import unittest
import tomllib
from pathlib import Path
from omegaconf import OmegaConf
from tokimeki.utils.config_helper import setup_config

BASE_CONFIG = Path("advanced-config-example.toml")

with BASE_CONFIG.open("rb") as f:
    target_config = tomllib.load(f)

class ConfigSetup(unittest.TestCase):
    def test_load_example_config(self):
        cfg = setup_config(BASE_CONFIG)
        self.assertIsNotNone(cfg)
        self.assertDictEqual(
            OmegaConf.to_container(cfg, resolve=True),
            target_config
        )