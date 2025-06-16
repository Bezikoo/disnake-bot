import disnake
from disnake.ext import commands
from config import Roles


class Avatar(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.Cog.listener('on_ready')
    async def ready (self):
        self.roundTable = self.bot.guild.get_role(Roles.roundTable)
        self.bouncer = self.bot.guild.get_role(Roles.bouncer)

    @commands.cooldown(1, 3, commands.BucketType.user)
    @commands.slash_command(name='avatar', description='Отримати аватар учасника')
    async def avatar(self, inter: disnake.GuildCommandInteraction, member: disnake.Member = None):
        """
        Parameters
        ----------
        member: Учасник
        """
        if member is None:
            member = inter.author
        embed = disnake.Embed(
            color=disnake.Color.greyple(),
            title=f'Аватар',
        )
        embed.set_image(url=member.display_avatar.url)
        embed.url = member.display_avatar.url
        embed.set_author(name=member.name, icon_url=member.display_avatar.url)
        await inter.response.send_message(embed=embed)

        if self.roundTable in inter.author.roles or self.bouncer in inter.author.roles:
            self.avatar.reset_cooldown(inter)

def setup(bot: commands.InteractionBot):
    bot.add_cog(Avatar(bot))
