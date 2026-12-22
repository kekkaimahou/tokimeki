import tomllib
from pathlib import Path
from omegaconf import OmegaConf
from dataclasses import dataclass, field

@dataclass
class FloatRange:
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
    delay: FloatRange = field(default_factory=lambda: FloatRange(min=2.0, max=3.0))
    delay_slash: FloatRange = field(default_factory=lambda: FloatRange(min=3.0, max=4.2))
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
    delay: FloatRange = field(default_factory=lambda: FloatRange(min=2.0, max=3.0))
    delay_slash: FloatRange = field(default_factory=lambda: FloatRange(min=3.0, max=4.2))
    auto_start: list[KLAutoStartConfig] = field(default_factory=list)

@dataclass
class GuildAutoClaimConfig:
    enabled: bool = False
    channel_ids: list[int] = field(default_factory=list)
    target_wishes: bool = False
    include_characters: list[str] = field(default_factory=list)
    exclude_characters: list[str] = field(default_factory=list)
    delay: float = 0.0

@dataclass
class GuildConfig:
    guild_id: int = 0
    auto_claim: GuildAutoClaimConfig = field(default_factory=GuildAutoClaimConfig)

@dataclass
class AppConfig:
    token: str = ""
    mudae_id: int = 432610292342587392
    app_commands_channel_id: int = 0
    auto_roll: AutoRollConfig = field(default_factory=AutoRollConfig)
    auto_kl: AutoKLConfig = field(default_factory=AutoKLConfig)
    guilds: list[GuildConfig] = field(default_factory=list)

default_config = OmegaConf.structured(AppConfig)

def setup_config(config_file: Path) -> AppConfig:
    with config_file.open("rb") as f:
        config_data = tomllib.load(f)
    user_config = OmegaConf.create(config_data)
    config: AppConfig = OmegaConf.merge(default_config, user_config) # user config < default config
    return config
    