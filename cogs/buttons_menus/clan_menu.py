import disnake
from disnake.ext import commands
from config import Emojis, Roles, Admins

class ClanButton(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.has_any_role(Roles.roundTable)
    @commands.slash_command(name='clan_menu', description='Надсилає меню вибору кланів')
    async def clan_menu(self, inter: disnake.GuildCommandInteraction):
        await inter.response.defer(ephemeral=True)

        embed=disnake.Embed(
            title='Клани',
            description='На нашому сервері є **3** клани:',
            color=disnake.Colour.from_rgb(47, 49, 54)
        )
        embed.add_field(
            name=f'{Emojis.druids}Druids',
            value=f'Лідер <@{Admins.veron}>',
            inline=False
        )
        embed.add_field(
            name=f'{Emojis.wizards}Shadow Wizards',
            value=f'Лідер <@{Admins.wildpants}>',
            inline=False
        )
        embed.add_field(
            name=f"{Emojis.knights}Shezarr's close ones",
            value=f'Лідер <@{Admins.ravenot}>',
            inline=False
        )
        embed.add_field(
            name='',
            value='*По ідеї кожен з кланів повинен мати свої плюшки та цікавинки, але наразі це лише декоративна роль. Можливо колись вібудеться якесь наповнення контентом, але то вже трясіть того лідера клану, до якого вступаєте!*'
        )
        embed.set_image(
            url='https://mystb.in/ParInternationalFreedom'
        )
        embed.set_author(
            name=self.bot.guild.name,
            icon_url=self.bot.guild.icon.url
        )
        embed.set_thumbnail(
            url='https://cdn-icons-png.flaticon.com/512/3065/3065231.png'
        )
        components=[
                disnake.ui.StringSelect(
                    custom_id='clan_roles',
                    options=[
                        disnake.SelectOption(label='Druids', description='Друїди', emoji=Emojis.druids, value=Roles.druids),
                        disnake.SelectOption(label='Shadow Wizards', description='Тіньові чарівники', emoji=Emojis.wizards, value=Roles.wizards),
                        disnake.SelectOption(label="Shezarr's close ones", description='Близькі Шезарріна', emoji=Emojis.knights, value=Roles.knights)
                    ],
                    placeholder='Обери роль',
                    max_values=1,
                )
            ]
        await inter.channel.send(
            embed=embed,
            components=components
        )
        
        await inter.edit_original_response(content='✅ Меню успішно надіслано!')

def setup(bot: commands.InteractionBot):
    bot.add_cog(ClanButton(bot))