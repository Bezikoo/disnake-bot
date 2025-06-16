import disnake
from disnake.ext import commands
from config import Roles

class FamLife(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.has_any_role(Roles.roundTable, Roles.bouncer)
    @commands.slash_command(name='publish', description='Надіслати контент до каналу')
    async def publish(self, inter: disnake.GuildCommandInteraction, member: disnake.Member, title: commands.String[str, 0, 256], description: commands.String[str, 0, 4096], content: str):
        """
        Parameters
        ----------
        title: Назва
        description: Опис
        content: Зображення/відео
        """

        await inter.response.defer(ephemeral=True)
        color = disnake.Color.random()
        embed = disnake.Embed(
            title=title,
            description=f'**Автор {member.mention}**',
            color=color
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        if description:
            embed.add_field(name=' ', value=description)

        await inter.channel.send(embed=embed)
        await inter.channel.send(content=content)
        await inter.edit_original_response(content='✅ Контент успішно опубліковано!')

def setup(bot: commands.InteractionBot):
    bot.add_cog(FamLife(bot))
