import disnake
from disnake.ext import commands
from config import Roles

class ClanMenuListener(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.roles = {
            Roles.druids: self.bot.guild.get_role(Roles.druids),
            Roles.wizards: self.bot.guild.get_role(Roles.wizards),
            Roles.knights: self.bot.guild.get_role(Roles.knights),
        }


    @commands.Cog.listener('on_dropdown')
    async def clan_menu_listener(self, inter: disnake.MessageInteraction):
        if inter.component.custom_id != 'clan_roles':
            return
        await inter.response.defer()

        role = self.roles.get(int(inter.values[0]))

        if role in inter.author.roles:
            return 

        for role_obj in self.roles.values():
            if role_obj in inter.author.roles:
                await inter.author.remove_roles(role_obj)


        await inter.author.add_roles(role)

def setup(bot: commands.InteractionBot):
    bot.add_cog(ClanMenuListener(bot))        
                