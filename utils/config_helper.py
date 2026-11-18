import tomllib
from pathlib import Path
from omegaconf import OmegaConf
from dataclasses import dataclass, field

@dataclass
class MinMaxFloat:
    min: float = 10.0
    max: float = 100.0

@dataclass
class KLAutoStartConfig:
    enabled: bool = True
    channel_id: int = 0
    slash_commands: bool = False

@dataclass
class RollAutoStartConfig:
    enabled: bool = True
    channel_id: int = 0
    roulette: str = ""

@dataclass
class AutoRollConfig:
    default_roulette: str = "$wa"
    delay: MinMaxFloat = field(default_factory=lambda: MinMaxFloat(min=2.0, max=3.0))
    delay_slash: MinMaxFloat = field(default_factory=lambda: MinMaxFloat(min=3.0, max=4.2))
    auto_click_buttons: str = "(?:kakera(?:P)|sp.)2?"
    auto_start: list[RollAutoStartConfig] = field(default_factory=list)

@dataclass
class AutoKLConfig:
    kl_confirm: list[str] = field(default_factory=lambda: [
        "spend",
        "gastar"
    ])
    many_pins: list[str] = field(default_factory=lambda: [
        "too many pins", 
        "muchas insignias"
    ])
    no_kakera: list[str] = field(default_factory=lambda: [
        "you need",
        "not enough kakera",
        "no tienes suficiente kakera",
        "te faltan"
    ])
    givescrap_confirm: list[str] = field(default_factory=lambda: [
        "are you sure you want to give",
        "realmente quieres dar"
    ])
    delay: MinMaxFloat = field(default_factory=lambda: MinMaxFloat(min=2.0, max=3.0))
    delay_slash: MinMaxFloat = field(default_factory=lambda: MinMaxFloat(min=3.0, max=4.2))
    auto_start: list[KLAutoStartConfig] = field(default_factory=list)

@dataclass
class AppConfig:
    token: str = ""
    mudae_id: int = 432610292342587392
    app_commands_channel_id: int = 0
    auto_roll: AutoRollConfig = field(default_factory=AutoRollConfig)
    auto_kl: AutoKLConfig = field(default_factory=AutoKLConfig)

default_config = OmegaConf.structured(AppConfig)

def setup_config(config_file: Path) -> AppConfig:
    with config_file.open("rb") as f:
        config_data = tomllib.load(f)
    user_config = OmegaConf.create(config_data)
    config: AppConfig = OmegaConf.merge(default_config, user_config) # user config < default config
    # if not isinstance(user_config.auto_kl.auto_start, list): 
    #     user_config.auto_kl.auto_start = [user_config.auto_kl.auto_start]
    # else:
    #     user_config.auto_kl.auto_start = [
    #         OmegaConf.merge(, )
    #         for kl_auto_start in user_config.auto_kl.auto_start
    #     ]
    return config
    