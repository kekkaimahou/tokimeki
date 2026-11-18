'''
=============================

Selfbot - MAIN

=============================
'''
import discord
from discord.ext import commands
import asyncio
import os
import tomllib
import logging
import argparse
from pathlib import Path
from utils.config_helper import setup_config, AppConfig

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

parser = argparse.ArgumentParser(description="Run the discord bot.")

parser.add_argument("--token", type=str, help="Discord user token")
parser.add_argument("--config", type=Path, help="Config file path")

args = parser.parse_args()

current_dir = Path(__file__).parent
cogs = ["cogs." + x.stem for x in current_dir.glob("cogs/*.py") if x.is_file() and not x.stem.startswith("_")]

config_file = args.config or current_dir / "config.toml"

config = setup_config(config_file)

discord.utils.setup_logging()

class MyBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix=commands.when_mentioned,
            help_command=None, # personally I don't use the help command but you can comment this out if you want
            self_bot=True, # (other users can't use your commands)
            afk=True, # this is so notifications actually work properly when the bot is running
            chunk_guilds_at_startup=False, # don't need member info
            member_cache_flags=discord.MemberCacheFlags.none(),
        )
        self.slash_commands: list[discord.SlashCommand] = []
        self.mudae_commands: list[discord.SlashCommand] = []
        self.config: AppConfig = config
    
    async def on_command(self, ctx):
        logger.debug(f"{ctx.author.name} used ({ctx.command.name}")
    
    async def update_cmds(self, channel: discord.TextChannel):
        apps = await channel.application_commands()
        self.slash_commands = [cmd for cmd in apps if isinstance(cmd, discord.SlashCommand)]
        self.mudae_commands = [cmd for cmd in self.slash_commands if cmd.application_id == self.config.mudae_id]

    @staticmethod
    def find_cmd(command_list: list[discord.SlashCommand], *name_chain: list[str]) -> None:
        for command in command_list:
            if command.name != name_chain[0]: continue
            if command.children and name_chain:
                return MyBot.find_cmd(command.children, *name_chain[1:])
            else:
                return command
                
    async def setup_hook(self):
        for cog in cogs:
            await self.load_extension(cog)
            logger.debug(f"Loaded cog: {cog}")
        self.add_check(self.global_check) # probably redundant due to self_bot=True
    
    async def global_check(self, ctx):
        return ctx.author.id == ctx.bot.user.id
    
    async def on_ready(self):
        logger.info(f"""Logged in successfully! User: {self.user.name}""")
        
        if self.config.app_commands_channel_id:
            app_commands_channel = self.get_channel(self.app_commands_channel_id)
            self.update_cmds(app_commands_channel)


async def main():
    async with MyBot() as bot:
        await bot.start(token)

if __name__ == "__main__":
    token = args.token or os.getenv("TOKEN") or config.token # Arguments > Environment variable > Config
    if not token:
        raise ValueError(
            "Token not found. Set the token through the config file, TOKEN environment variable or command line arguments."
        )
    asyncio.run(main())
