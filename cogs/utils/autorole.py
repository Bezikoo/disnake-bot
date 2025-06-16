from disnake.ext import commands
from config import Roles

class Autorole(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.guest = self.bot.guild.get_role(Roles.guest)

    @commands.Cog.listener('on_member_join')
    async def member_join(self, member):
        await member.add_roles(self.guest)

def setup(bot: commands.InteractionBot):
    bot.add_cog(Autorole(bot))