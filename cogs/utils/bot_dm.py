import disnake
from disnake.ext import commands
from config import Channels

class BotDm(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.channel = self.bot.guild.get_channel(Channels.botDm)

    @commands.Cog.listener()
    async def on_message(self, message: disnake.Message):
        if isinstance(message.channel, disnake.DMChannel):
            if not message.author.bot:
                content = message.content
                attachments_urls = " ".join([attachment.url for attachment in message.attachments])
                combined_message = f"**Повідомлення від {message.author.mention}:**\n{content}\n{attachments_urls}".strip()

                if combined_message:
                    await self.channel.send(content=combined_message)

def setup(bot: commands.InteractionBot):
    bot.add_cog(BotDm(bot))