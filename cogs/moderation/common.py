import disnake
from disnake.ext import commands
from config import Roles
import re

class Fundamentals(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.has_any_role(Roles.roundTable)
    @commands.slash_command(name='ban', description='Забанити користувача')
    async def ban(self, inter: disnake.GuildCommandInteraction, user: disnake.User, reason: commands.String[str, 0, 512] = '-', delete_messages: str = commands.param(choices=[
        'Не видаляти',
        'За останню годину',
        'За останні 6 годин',
        'За останні 12 годин',
        'За останні 24 години',
        'За останні 3 дні',
        'За останні 7 днів'
    ])):
        """
        Parameters
        ----------
        user: Користувач
        reason: Причина
        delete_messages: Видалити повідомлення користувача за певний період часу
        """

        match delete_messages:
            case 'Не видаляти':
                duration_seconds = 0
            case 'За останню годину':
                duration_seconds = 3600
            case 'За останні 6 годин':
                duration_seconds = 21600
            case 'За останні 12 годин':
                duration_seconds = 43200
            case 'За останні 24 години':
                duration_seconds = 86400
            case 'За останні 3 дні':
                duration_seconds = 259200
            case 'За останні 7 днів':
                duration_seconds = 604800
            case _:
                duration_seconds = 0
        full_reason = f'{reason} (by: {inter.author.id})'
        try:
            await inter.guild.ban(user, reason=full_reason, clean_history_duration=duration_seconds)
        except disnake.HTTPException:
            await inter.response.send_message(f'❌ Не вдалося забанитии {user.mention}', ephemeral=True)
            return
        await inter.response.send_message(f'✅ {user.mention} був забанений', ephemeral=True)


    @commands.has_any_role(Roles.roundTable)
    @commands.slash_command(name='unban', description='Розбанити користувача')
    async def unban(self, inter: disnake.GuildCommandInteraction, user: disnake.User, reason: commands.String[str, 0, 512] = '-'):
        """
        Parameters
        ----------
        user: Користувач
        reason: Причина
        """
        full_reason = f'{reason} (by: {inter.author.id})'
        try:
            await inter.guild.unban(user, reason=full_reason)
        except disnake.HTTPException:
            await inter.response.send_message(f'❌ Такого бану не існує', ephemeral=True)
            return
        await inter.response.send_message(f'✅ {user.mention} був розбанений', ephemeral=True)


    @commands.has_any_role(Roles.roundTable, Roles.bouncer)
    @commands.slash_command(name='clear', description='Видалити скоп повідомлень')
    async def clear(self, inter: disnake.GuildCommandInteraction, amount: commands.Range[int, 1, 50], user: disnake.User = None):
        """
        Parameters
        ----------
        amount: Кількість повідомлень для видалення
        user: Фільтр по користувачу
        """
        await inter.response.defer(ephemeral=True)
        check = lambda m: True if user is None else m.author.id == user.id

        deleted = await inter.channel.purge(limit=amount, check=check, bulk=True)
        await inter.edit_original_response(f'🗑 Було видалено {len(deleted)} повідомлень')

    @commands.has_any_role(Roles.roundTable, Roles.bouncer)
    @commands.slash_command(name='kick', description='Кікнути користувача')
    async def kick(self, inter: disnake.GuildCommandInteraction, member: disnake.Member, reason: commands.String[str, 0, 512] = '-'):
        """
        Parameters
        ----------
        member: Учасник
        reason: Причина
        """
        full_reason = f'{reason} (by: {inter.author.id})'
        try:
            await member.kick(reason=full_reason)
        except disnake.HTTPException:
            await inter.response.send_message(f'❌ Такого учасника немає на сервері', ephemeral=True)
            return    
        await inter.response.send_message(f'✅ {member.mention} був кікнутий', ephemeral=True)


    @commands.has_any_role(Roles.roundTable, Roles.bouncer)
    @commands.slash_command(name='timeout', description='Дати тайм-аут')
    async def timeout(self, inter: disnake.GuildCommandInteraction, member: disnake.Member, duration: str, reason: commands.String[str, 0, 512] = '-'):
        """
        Parameters
        ----------
        member: Учасник
        duration: Тривалість тайм-ауту (s, m, h, d)
        """

        duration_regex = r"(\d+)([smhd])"
        match = re.match(duration_regex, duration)
        if match:
            value, unit = match.groups()
            value = int(value)

            if unit == 's':
                seconds = value
            elif unit == 'm':
                seconds = value * 60
            elif unit == 'h':
                seconds = value * 3600
            elif unit == 'd':
                seconds = value * 86400
        else:

            seconds = 0
        if seconds == 0:
            await inter.response.send_message(f'❌ Тривалість не може дорівнювати 0!', ephemeral=True)
            return    

        full_reason = f'{reason} (by: {inter.author.id})'
        try:
            await member.timeout(duration=seconds, reason=full_reason)
        except disnake.HTTPException:
            await inter.response.send_message(f'❌ Тривалість не може бути більша 28 днів!', ephemeral=True)
            return
        await inter.response.send_message(f'✅ {member.mention} було видано тайм-аут', ephemeral=True)


    @commands.has_any_role(Roles.roundTable, Roles.bouncer)
    @commands.slash_command(name='untimeout', description='Зняти тайм-аут')
    async def untimeout(self, inter: disnake.GuildCommandInteraction, member: disnake.Member):
        """
        Parameters
        ----------
        member: Учасник
        """

        await member.timeout(duration=None)
        await inter.response.send_message(f'✅ З {member.mention} було знято тайм-аут', ephemeral=True)    

def setup(bot: commands.InteractionBot):
    bot.add_cog(Fundamentals(bot))
