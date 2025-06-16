import disnake
from disnake.ext import commands
from config import Emojis, Roles

class GameRoles(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.has_any_role(Roles.roundTable)
    @commands.slash_command(name='role_menu', description='Надсилає меню вибору ролей')
    async def role_menu(self, inter: disnake.GuildCommandInteraction):
        await inter.response.defer(ephemeral=True)

        embed=disnake.Embed(
            title='Пінг ролі',
            description='Обравши роль, ти отримуватимеш інфу щодо початку гри, різних івентів і т. п.',
            color=disnake.Colour.from_rgb(47, 49, 54)
        )
        embed.set_image(
            url='https://mystb.in/ParInternationalFreedom'
        )
        embed.set_author(
            name=self.bot.guild.name,
            icon_url=self.bot.guild.icon.url
        )
        embed.set_thumbnail(
            url='https://cdn-icons-png.flaticon.com/512/1875/1875683.png'
        )
        components=[
                disnake.ui.StringSelect(
                    custom_id='choose_roles',
                    options=[
                        disnake.SelectOption(label='mein kampf', description='Роль для гравців Minecraft', emoji=Emojis.minecraft, value=Roles.minecraft),
                        disnake.SelectOption(label='Jackbox', description='Роль для гравців Jackbox', emoji=Emojis.jackbox, value=Roles.jackbox),
                        disnake.SelectOption(label='Birthday ping', description='Згадується, коли у когось день народження', emoji='🎂', value=Roles.bday_ping),
                        disnake.SelectOption(label='Прибрати ролі', description='Обери ролі які хочеш прибрати', emoji='🚫', value='remove')
                    ],
                    placeholder='Обери роль',
                    min_values=0,
                    max_values=4,
                )
            ]
        
        await inter.channel.send(
            embed=embed,
            components=components
        )

        await inter.edit_original_response(content='✅ Меню успішно надіслано!')

def setup(bot: commands.InteractionBot):
    bot.add_cog(GameRoles(bot))