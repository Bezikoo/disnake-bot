import disnake
from disnake import TextInputStyle
from config import Roles, Channels


class Modal(disnake.ui.Modal):
    def __init__(self):

        components = [
            disnake.ui.TextInput(
                label='Як до тебе звертатися?',
                custom_id='name',
                style=TextInputStyle.short
            ),
            disnake.ui.TextInput(
                label='Скільки тобі років?',
                custom_id='age',
                style=TextInputStyle.short
            ),
            disnake.ui.TextInput(
                label='Твоя стать',
                custom_id='sex',
                style=TextInputStyle.short
            ),
            disnake.ui.TextInput(
                label='Яке в тебе хобі? Чим захоплюєшся?',
                custom_id='hobby',
                style=TextInputStyle.long
            ),
            disnake.ui.TextInput(
                label='Ти готовий(а) дотримуватись правил сервера?',
                custom_id='rules',
                style=TextInputStyle.short
            )
        ]
        super().__init__(title='Анкета', components=components, custom_id='verify_modal', timeout=600)
    
    async def callback(self, inter: disnake.ModalInteraction) -> None:
        guest = inter.guild.get_role(Roles.guest)
        standby = inter.guild.get_role(Roles.standby)
        name = inter.text_values['name']
        age = inter.text_values['age']
        sex = inter.text_values['sex']
        hobby = inter.text_values['hobby']
        rules = inter.text_values['rules']
        channel = inter.guild.get_channel(Channels.surveyLogs)

        embed = disnake.Embed(
            title='Анкета',
            description=f'Нікнейм: {inter.author.mention} | {inter.author.display_name}',
            color=disnake.Colour.from_rgb(87, 242, 135),
            timestamp=disnake.utils.utcnow()
        )
        embed.add_field(name='**Як до тебе звертатись?**', value=name, inline=False)
        embed.add_field(name='**Скільки тобі років?**', value=age, inline=False)
        embed.add_field(name='**Твоя стать**', value=sex, inline=False)
        embed.add_field(name='**Ти готовий(а) дотримуватись правил сервера?**', value=rules, inline=False)
        embed.add_field(name='**Яке в тебе хобі? Чим захоплюєшся?**', value=hobby, inline=False)
        embed.set_thumbnail(url=inter.author.display_avatar.url)

        await inter.author.add_roles(standby)
        await inter.author.remove_roles(guest)

        await inter.response.send_message(
            'Дякуємо за заповнення анкети! Очікуй на повідомлення від адміністрації для подальшої перевірки у голосовому каналі',
            ephemeral=True
        )
        await channel.send(content='@everyone', embed=embed)