import discord
from discord.ext import commands
import asyncio
import time
import logging
from tokimeki.utils.config_helper import AppConfig

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

class MyBot(commands.Bot):
    def __init__(self, config: AppConfig, cog_list: list[str]):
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
        self.cog_list: list[str] = cog_list
        self._update_task: asyncio.Task | None = None
        self._last_update: float = 0.0
        self._cooldown: float = 60.0
    
    async def update_cmds(self, channel: discord.TextChannel):
        logger.debug("Command update triggered.")
        
        # Reuse an existing update if one is running.
        if self._update_task is not None and not self._update_task.done():
            return await self._update_task

        # Respect the cooldown.
        if time.monotonic() - self._last_update < self._cooldown:
            return

        # Create a single shared task.
        self._update_task = asyncio.create_task(self._do_update(channel))

        return await self._update_task

    async def _do_update(self, channel: discord.TextChannel):
        try:
            await self._actual_update(channel)
            self._last_update = time.monotonic()
        finally:
            self._update_task = None
    
    async def on_command(self, ctx: commands.Context):
        logger.debug(f"{ctx.author.name} used ({ctx.command.name}")
    
    async def _actual_update(self, channel: discord.TextChannel):
        now = time.monotonic()
        apps = await channel.application_commands()
        self.slash_commands = [cmd for cmd in apps if isinstance(cmd, discord.SlashCommand)]
        self.mudae_commands = [cmd for cmd in self.slash_commands if cmd.application_id == self.config.mudae_id]
        logger.debug(f"Finished updating commands in #{channel.name}. {self.slash_commands} regular commands and {self.mudae_commands} mudae commands are available")

    @staticmethod
    def find_cmd(command_list: list[discord.SlashCommand], *name_chain: list[str]) -> None:
        for command in command_list:
            if command.name != name_chain[0]: continue
            if command.children and name_chain:
                return MyBot.find_cmd(command.children, *name_chain[1:])
            else:
                return command
                
    async def setup_hook(self):
        for cog in self.cog_list:
            await self.load_extension(cog)
            logger.debug(f"Loaded cog: {cog}")
        self.add_check(self.global_check) # probably redundant due to self_bot=True
    
    async def global_check(self, ctx: commands.Context):
        return ctx.author.id == ctx.bot.user.id
    
    async def on_ready(self):
        logger.info(f"""Logged in successfully! User: {self.user.name}""")
        
        if self.config.app_commands_channel_id:
            app_commands_channel = self.get_channel(self.app_commands_channel_id)
            self.update_cmds(app_commands_channel)