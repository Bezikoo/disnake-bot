import disnake
from disnake.ext import commands
from config import Roles

class VerifyButton(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot    

    @commands.has_any_role(Roles.roundTable)
    @commands.slash_command(name='verify_button', description='Надіслати кнопку для верифікації')
    async def verify_button(self, inter: disnake.GuildCommandInteraction):
        await inter.response.defer(ephemeral=True)

        embed = disnake.Embed(
            title='Вітаємо!',
            description='Щоб пройти далі тобі необхідно надіслати коротеньку анкету, аби ми могли дізнатися про тебе трішки більше. Після цього з тобою зв\'яжеться адміністрація для перевірки у голосовому каналі.',
            color=disnake.Colour.from_rgb(87, 242, 135),
        )

        embed.set_author(
            name=self.bot.guild.name,
            icon_url=self.bot.guild.icon.url
        )

        embed.set_thumbnail(
            url='https://www.nist.gov/sites/default/files/styles/960_x_960_limit/public/images/2022/03/29/Survey.png'
        )

        await inter.channel.send(
            embed=embed,
            components=[
                disnake.ui.Button(
                    label='Подати анкету',
                    style=disnake.ButtonStyle.success,
                    custom_id='survey'
                )
            ]
        )

        await inter.edit_original_response(content='✅ Кнопка успішно надіслана!')

def setup(bot: commands.InteractionBot):
    bot.add_cog(VerifyButton(bot))