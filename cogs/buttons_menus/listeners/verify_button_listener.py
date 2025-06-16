import disnake
from disnake.ext import commands
from config import Roles
from cogs.modals.verify_modal import Modal

class VerifyListener(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener('on_ready')
    async def ready(self):    
        self.guest = self.bot.guild.get_role(Roles.guest)

    @commands.Cog.listener('on_button_click')
    async def verify_listener(self, inter: disnake.MessageInteraction):
        if inter.component.custom_id != 'survey':
            return
        if self.guest in inter.author.roles:
            await inter.response.send_modal(modal=Modal())
        else:
            await inter.response.send_message(
                '❌ Ти вже надіслав(ла) анкету або вже верифікований(на)',
                ephemeral=True
            )

def setup(bot: commands.InteractionBot):
    bot.add_cog(VerifyListener(bot))