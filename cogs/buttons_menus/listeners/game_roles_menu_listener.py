import disnake
from disnake.ext import commands
from config import Roles

class GameRolesListener(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.roles = {
            Roles.minecraft: self.bot.guild.get_role(Roles.minecraft),
            Roles.jackbox: self.bot.guild.get_role(Roles.jackbox),
            Roles.bday_ping: self.bot.guild.get_role(Roles.bday_ping)
        }

    @commands.Cog.listener('on_dropdown')
    async def game_roles_listener(self, inter: disnake.MessageInteraction):
        if inter.component.custom_id != 'choose_roles':
            return
        await inter.response.defer()

        if not inter.values:
            return
    
        to_remove = []
        chosen_roles = {int(value) for value in inter.values if value != 'remove'}

        if 'remove' in inter.values:
            if len(inter.values) == 1:
                for role in self.roles.values():
                    if role in inter.author.roles:
                        to_remove.append(role)
                await inter.author.remove_roles(*to_remove)
                return

            for role_id in inter.values:
                if role_id != 'remove':
                    role = self.roles.get(int(role_id))
                    if role in inter.author.roles:
                        to_remove.append(role)
            await inter.author.remove_roles(*to_remove)        
            return
        
        to_add = []
                
        for role_id in chosen_roles:
            role = self.roles.get(role_id)
            if role is not None and role not in inter.author.roles:
                to_add.append(role)


        await inter.author.add_roles(*to_add)    

def setup(bot: commands.InteractionBot):
    bot.add_cog(GameRolesListener(bot))