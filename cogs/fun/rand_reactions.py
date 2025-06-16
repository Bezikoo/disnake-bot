import disnake
from disnake.ext import commands
import random
from config import Misc

class RandReactions(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener('on_message')
    async def message(self, message: disnake.Message):
        if random.random() <= Misc.emoji_chance:
            if not isinstance(message.channel, disnake.DMChannel):
                if not message.author.bot:
                    emojis = self.bot.guild.emojis
                    emoji = random.choice(emojis)
                    await message.add_reaction(emoji)

def setup(bot):
    bot.add_cog(RandReactions(bot))                