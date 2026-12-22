'''
=============================

Selfbot - MAIN

=============================
'''
import discord
import asyncio
import os
import tomllib
import argparse
from pathlib import Path
from tokimeki.utils.config_helper import setup_config
from tokimeki.bot import MyBot

parser = argparse.ArgumentParser(description="Run the discord bot.")

parser.add_argument("--token", type=str, help="Discord user token")
parser.add_argument("--config", type=Path, help="Config file path")

args = parser.parse_args()

current_dir = Path(__file__).parent
cogs = [
    "tokimeki.cogs." + x.stem
    for x in current_dir.glob("tokimeki/cogs/*.py") 
    if x.is_file() and not x.stem.startswith("_")
]

config_file = args.config or current_dir / "config.toml"

config = setup_config(config_file)

discord.utils.setup_logging()

async def main():
    async with MyBot(config=config, cog_list=cogs) as bot:
        await bot.start(token)

if __name__ == "__main__":
    token = args.token or os.getenv("TOKEN") or config.token # Arguments > Environment variable > Config
    if not token:
        raise ValueError(
            "Token not found. Set the token through the config file, TOKEN environment variable or command line arguments."
        )
    asyncio.run(main())
