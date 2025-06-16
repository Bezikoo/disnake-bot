from disnake.ext import commands
import disnake
from config import Roles, Channels
from cogs.utils.errors import SelfVerify

class Verify(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot
        
    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.svitlicia = self.bot.guild.get_channel(Channels.svitlicia)
        self.standby = self.bot.guild.get_role(Roles.standby)
        self.commoner = self.bot.guild.get_role(Roles.commoner)

    async def verify(self, inter: disnake.GuildCommandInteraction, member: disnake.Member):
        if self.standby not in member.roles:
            await inter.response.send_message(
                '❌ Учасник ще не надіслав анкету або вже верифікований',
                ephemeral=True
            )
            raise SelfVerify
        else:
            await member.add_roles(self.commoner)
            await member.remove_roles(self.standby)
            await inter.response.send_message(
                f'✅ Учасника {member.mention} успішно верифіковано!',
                ephemeral=True
            )
            await self.svitlicia.send(f'👋 Вітаємо {member.mention} на сервері! Ласкаво просимо!')
    
    @commands.has_any_role(Roles.roundTable, Roles.inspector, Roles.bouncer)
    @commands.user_command(name='Verify', description='Верифікувати учасника',)
    async def verify_user_command(self, inter: disnake.GuildCommandInteraction, member: disnake.Member):
        await self.verify(inter, member)

    @commands.has_any_role(Roles.roundTable, Roles.inspector, Roles.bouncer)
    @commands.slash_command(name='verify', description='Верифікувати учасника', )
    async def verify_slash_command(self, inter: disnake.GuildCommandInteraction, member: disnake.Member):
        await self.verify(inter, member)

def setup(bot: commands.InteractionBot):
    bot.add_cog(Verify(bot))
