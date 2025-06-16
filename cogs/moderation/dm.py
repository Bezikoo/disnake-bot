import disnake
from disnake.ext import commands
from config import Roles, Admins, Channels


class Dm(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.hopke = self.bot.guild.get_member(Admins.hopke)
        self.logs = self.bot.guild.get_channel(Channels.logs)

    @commands.has_any_role(Roles.roundTable)
    @commands.slash_command(name='dm', description='ПП від імені бота')
    async def dm(self, inter: disnake.GuildCommandInteraction, member: disnake.Member, *, message: str):
        """
        Parameters
        ----------
        member: Учасник
        message: Повідомлення
        """

        try:
            await member.send(message)
            embed = disnake.Embed(
                title='Приватне повідомлення',
                description=f'{inter.author.mention} відправив ПП {member.mention}:\n {message}',
                timestamp=disnake.utils.utcnow(),
                color=disnake.Color.green()
            )
            embed.set_author(name=self.bot.user.display_name, icon_url=self.bot.user.display_avatar.url)
            embed.set_thumbnail(url=inter.author.display_avatar.url)
            await self.logs.send(embed=embed)
        except disnake.Forbidden:
            await inter.response.send_message(f'❌ Не вдалося відправити ПП {member.mention}', ephemeral=True)
            return
        await inter.response.send_message(f'✅ ПП було відправлено {member.mention}', ephemeral=True)

def setup(bot: commands.InteractionBot):
    bot.add_cog(Dm(bot))        