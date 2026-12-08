'''
=============================

Selfbot - Auto Roll & Auto Click Roll Buttons

=============================

Commands:
start_roll [roulette] [#channel]
stop_roll [#channel]
restart_roll [#channel]
stop_all_roll
list_roll
Example:
start_roll $wa - starts rolling $wa with text commands
start_roll /wa - starts rolling /wa with slash commands
If no slash command is found, defaults to $wa.

=============================
'''
from __future__ import annotations
import discord
from discord.ext import commands
import asyncio
import time
import random
import typing
import logging
from collections.abc import Callable
import re

if typing.TYPE_CHECKING:
    from bot import MyBot

logger = logging.getLogger(__name__)

ROLL_TYPES = ("wa", "wg", "wx", "ha", "hg", "hx", "ma", "mg", "mx")

def convert_roulette(argument: str) -> tuple[bool, str]:
        if len(argument) != 3: raise TypeError()
        
        match argument[0]:
            case "$":
                slash = False
            case "/":
                slash = True
        
        if argument[1:] not in ROLL_TYPES: raise TypeError()
        return slash, argument[1:]

class RouletteConverter(commands.Converter):
    async def convert(self, ctx: commands.Context, argument: str):
        try:
            return convert_roulette(argument)
        except TypeError:
            raise commands.BadArgument()

# the Roll instance
class RollSession:
    def __init__(
        self, 
        bot: MyBot, 
        /, 
        channel: discord.abc.Messageable, 
        command="$wa",
        persistent=False,
        start=False
    ):
        self.is_roll: bool = False
        self.roll_channel: discord.abc.Messageable = channel
        self.next_roll: float = time.monotonic()
        self.roll_task: asyncio.Task | None = None
        self.bot: MyBot = bot
        self.persistent: bool = persistent
        self.command: str | discord.Interaction | None = command
        self.using_text_cmds: bool = isinstance(command, str)
        
        if start:
            self._start_roll()

    def _start_roll(self) -> None:
        if self.roll_task or self.is_roll:
            self._stop_roll()
        self.is_roll = True
        self.roll_task = asyncio.create_task(self._auto_roll_loop())
    
    def _stop_roll(self) -> None:
        self.is_roll = False
        if self.roll_task and not self.roll_task.done():
            self.roll_task.cancel()
            self.roll_task = None
    
    def _check_message_components(self, message: discord.Message, regex_match: str) -> list[discord.Button]:
        if not message.components: return []
        return [button for button in message.components[0].children if re.search(regex_match, button.emoji.name) or button.style != discord.ButtonStyle.secondary]
        
    async def _auto_roll_loop(self) -> None:
        logger.debug("Auto roll loop started.")
        while self.is_roll:
            now = time.monotonic()
            if now >= self.next_roll and self.roll_channel:
                logger.debug(f"Rolling at channel ID {self.roll_channel.id}")
                try:
                    await self._send_command()
                    if self.using_text_cmds:
                        self.next_roll = now + random.uniform(self.bot.config.auto_roll.delay.min, self.bot.config.auto_roll.delay.max)
                    else:
                        self.next_roll = now + random.uniform(self.bot.config.auto_roll.delay_slash.min, self.bot.config.auto_roll.delay_slash.max)
                except asyncio.exceptions.CancelledError as exc:
                    raise
                except Exception as exc:
                    logger.debug("Failed sending roll message: ", exc_info=True)
                    pass
            await asyncio.sleep(1)

    async def _send_command(self):
        if isinstance(self.command, str):
            await self.roll_channel.send(self.command)
        elif isinstance(self.command, Callable):
            await self.command(self.roll_channel)
        else:
            return
   
    def start(self):
        self._start_kl()
   
    def destroy(self):
        self._stop_roll()

    async def on_ready(self):
        if (
            self.persistent
            and (not self.roll_task or self.roll_task.done())
        ):
            logger.debug("Starting roll from ready event.")
            self._start_roll()

    async def on_message(self, message: discord.Message):
        if (not self.is_roll) or (self.roll_channel.id != message.channel.id) or (self.bot.config.mudae_id != message.author.id): return
        click_queue = self._check_message_components(message, self.bot.config.auto_roll.auto_click_buttons)
        if click_queue:
            for button in click_queue:
                try:
                    await button.click()
                except Exception as e:
                    logger.debug(f"Button click {button.emoji.name} failed, ignoring exception.")
                await asyncio.sleep(2)

# manager for Roll instances
class AutoRoll(commands.Cog):
    def __init__(self, bot: MyBot):
       self.bot: MyBot = bot
       self.roll_sessions: dict[int, RollSession] = {}
       self.initialized_instances: bool = False

    @commands.Cog.listener()
    async def on_ready(self):
        if not self.initialized_instances: # initialize RollSession instance from config only once
            for auto_start_config in self.bot.config.auto_roll.auto_start:
                if (
                    auto_start_config.enabled
                    and auto_start_config.channel_id
                ):
                    converted_roulette = convert_roulette(auto_start_config.roulette)
                    channel = self.bot.get_channel(auto_start_config.channel_id)
                    if not converted_roulette[0]: 
                        self.roll_sessions[channel.id] = RollSession(
                            self.bot,
                            channel=channel,
                            command="$" + converted_roulette[1],
                            persistent=True
                        )
                    else:
                        if not self.bot.mudae_commands: await self.bot.update_cmds(channel)
                        self.roll_sessions[channel.id] = RollSession(
                        self.bot,
                            channel=channel,
                            command=self.bot.find_cmd(self.bot.mudae_commands, converted_roulette[1]),
                            persistent=True
                        )
            self.initialized_instances = True
        # delegate event to Roll instances
        async with asyncio.TaskGroup() as tg:
            for session in self.roll_sessions.values():
                tg.create_task(session.on_ready())

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # delegate event to Roll instance with same id as its channel
        if message.channel.id not in self.roll_sessions.keys(): return
        await self.roll_sessions[message.channel.id].on_message(message)

    @commands.command()
    async def start_roll(
        self,
        ctx: commands.Context,
        use_slash: typing.Optional[typing.Literal["slash"]] = False,
        roulette: typing.Optional[RouletteConverter] = (False, "wa"),
        channel: typing.Optional[typing.Union[discord.TextChannel, discord.Thread]] = None,
    ):
        target: discord.abc.Messageable = channel if channel is not None else ctx.channel
        if not roulette[0]:
            self.roll_sessions[target.id] = RollSession(
                self.bot,
                channel=target,
                start=True,
                command="$" + roulette[1]
            )
        else:
            if not self.bot.mudae_commands: await self.bot.update_cmds(ctx.channel)
            self.roll_sessions[target.id] = RollSession(
                self.bot,
                channel=target,
                start=True,
                command=self.bot.find_cmd(self.bot.mudae_commands, roulette[1]),
            )
        await ctx.message.add_reaction("✅")
    
    @commands.command()
    async def restart_roll(
        self,
        ctx: commands.Context,
        channel: typing.Optional[typing.Union[discord.TextChannel, discord.Thread]] = None,
    ):
        target: discord.abc.Messageable = channel if channel is not None else ctx.channel
        if target.id not in self.roll_sessions:
            await ctx.reply("Channel instance does not exist.")
            return

        self.roll_sessions[target.id].start()

        await ctx.message.add_reaction("✅")


    @commands.command()
    async def stop_roll(self, ctx: commands.Context, channel: typing.Union[discord.TextChannel, discord.Thread] = None):
        target: discord.abc.Messageable = channel if channel is not None else ctx.channel
        if target.id in self.roll_sessions:
            await ctx.reply("Channel instance is already running. Stop it first before starting again.")
            return

        try:
            self.roll_sessions[target.id].destroy()
            del self.roll_sessions[target.id]
        except:
            await ctx.reply("Channel does not have an active Roll session.")
            return

        await ctx.message.add_reaction("✅")
    
    @commands.command()
    async def stop_all_roll(self, ctx: commands.Context):
        for session in tuple(self.roll_sessions.keys()):
            self.roll_sessions[session].destroy()
            del self.roll_sessions[session]
        
        await ctx.message.add_reaction("✅")
    
    @commands.command()
    async def list_roll(self, ctx: commands.Context):
        output = [
            f"<#{session.roll_channel.id}> | ID: {session.roll_channel.id} | {'/' if not session.using_text_cmds else ''}{session.command}"
            for session in self.roll_sessions.values()
        ]
        await ctx.reply("\n".join(output))

async def setup(bot):
    await bot.add_cog(AutoRoll(bot))
