from disnake.ext import commands
from disnake.ext.commands.errors import MissingAnyRole, CommandOnCooldown, MemberNotFound
from cogs.utils.errors import SelfVerify

class ErrorHandler(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_slash_command_error(self, inter, error):
        if isinstance(error, MissingAnyRole):
            await inter.send('❌ Ти не можеш цього зробити', ephemeral=True)
        elif isinstance(error, CommandOnCooldown):
            seconds = round(error.retry_after, 2)
            await inter.send(f"🕒 Не так швидко! Спробуй через **{seconds} сек.**", ephemeral=True)
        elif isinstance(error, MemberNotFound):
            await inter.send('❌ Учасника не знайдено', ephemeral=True)
        elif isinstance(error, SelfVerify):
            pass   
        else:
            raise error

    @commands.Cog.listener()
    async def on_user_command_error(self, inter, error):
        if isinstance(error, MissingAnyRole):
            await inter.send('❌ Ти не можеш цього зробити', ephemeral=True)
        elif isinstance(error, CommandOnCooldown):
            seconds = round(error.retry_after, 2)
            await inter.send(f"🕒 Не так швидко! Спробуй через **{seconds} сек.**", ephemeral=True)
        elif isinstance(error, SelfVerify):
            pass    
        else:
            raise error

def setup(bot: commands.InteractionBot):
    bot.add_cog(ErrorHandler(bot))        