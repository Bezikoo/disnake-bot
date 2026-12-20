import disnake
from disnake.ext import commands, tasks
from motor import motor_asyncio
from datetime import datetime
from config import Channels, Roles
import pytz
import asyncio


def _safe_replace(dt, **kw):
    try:
        return dt.replace(**kw)
    except ValueError:
        return dt.replace(**{**kw, 'day': 28})


class Bday(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.months = {
            1: 'січня', 2: 'лютого', 3: 'березня', 4: 'квітня', 5: 'травня', 6: 'червня',
            7: 'липня', 8: 'серпня', 9: 'вересня', 10: 'жовтня', 11: 'листопада', 12: 'грудня'
        }

    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.collection: motor_asyncio.AsyncIOMotorCollection = self.bot.db['members']
        self.bday_channel: disnake.TextChannel = self.bot.guild.get_channel(Channels.bday_channel)
        self.bday_ping = self.bot.guild.get_role(Roles.bday_ping)
        self.svitlicia: disnake.TextChannel = self.bot.guild.get_channel(Channels.svitlicia)
        self.zhittya_gromady: disnake.TextChannel = self.bot.guild.get_channel(Channels.zhittya_gromady)
        self.bdays = await self.collection.find(
            {'bday': {'$ne': None}},
            {'_id': 1, 'bday': 1}
        ).to_list(None)

        if not self.check_bday.is_running():
            self.check_bday.start()
        if not self.check_avatar.is_running():
            self.check_avatar.start()

    @commands.cooldown(1, 3, commands.BucketType.user)
    @commands.slash_command(name='bday_set', description='Встановити дату народження')
    async def bday_set(self, inter: disnake.GuildCommandInteraction, date: str):

        """
        Parameters
        ----------
        date: ДД/ММ(/РРРР)
        """        
        await inter.response.defer(ephemeral=True)
        query = await self.collection.find_one({'_id': inter.author.id}, {'bday': 1})
        if query is None:
            await self.collection.insert_one(
            {
                '_id': inter.author.id,
                'level': 1,
                'xp': 0.0,
                'messages': 0,
                'voice': 0.0,
                'levelup_notify': True,
                'candies': 0,
                'candies_cd': None,
                'bday': None
            }
        )
        
            query = {
                '_id': inter.author.id,
                'level': 1,
                'xp': 0.0,
                'messages': 0,
                'voice': 0.0,
                'levelup_notify': True,
                'candies': 0,
                'candies_cd': None,
                'bday': None
            }
        try:    
            if query['bday'] is not None:
                return await inter.edit_original_response('❌ Ви вже встановили дату народження. Для зміни зверніться до адміністрації')
        except KeyError:
            await self.collection.update_one({'_id': inter.author.id}, {'$set': {'bday': None}}, upsert=True)    
        try:
            if len(date.split('/')) == 2:
                bday = datetime.strptime(date, '%d/%m')
            else:
                bday = datetime.strptime(date, '%d/%m/%Y')
        except ValueError:
            return await inter.edit_original_response('❌ Невірний формат дати. Правильний: ДД/ММ або ДД/ММ/РРРР')
        
        bday_str = bday.strftime('%d/%m/%Y')

        components = [
            disnake.ui.Button(label='Так', style=disnake.ButtonStyle.success, custom_id=f'set_bday_{inter.author.id}_{bday_str}'),
            disnake.ui.Button(label='Ні', style=disnake.ButtonStyle.danger, custom_id=f'cancel_set_bday_{inter.author.id}')
        ]

        if bday.year == 1900:
            date = f'{bday.day} {self.months[bday.month]}'
        else:
            date = f'{bday.day} {self.months[bday.month]} {bday.year} року'

        await inter.edit_original_response(content=f'Твій день народження **{date}**?', components=components)

    @commands.cooldown(1, 3, commands.BucketType.user)
    @commands.has_any_role(Roles.roundTable, Roles.bouncer)
    @commands.slash_command(name='bday_rm', description='Видалити дату народження')
    async def bday_rm(self, inter: disnake.GuildCommandInteraction, user: disnake.User):
        components = [
            disnake.ui.Button(label='Видалити', style=disnake.ButtonStyle.danger, custom_id=f'delete_bday_{inter.author.id}_{user.id}'),
            disnake.ui.Button(label='Скасувати', style=disnake.ButtonStyle.secondary, custom_id=f'cancel_bday{inter.author.id}')
        ]

        await inter.response.send_message(f'Ти впевнений(на), що хочеш видалити дату народження користувача {user.mention}?', ephemeral=True, components=components)

    @commands.Cog.listener('on_button_click')
    async def add_bday(self, inter: disnake.MessageInteraction):
        if inter.component.custom_id.startswith(f'set_bday_{inter.author.id}'):
            parts = inter.component.custom_id.split('_')
            bday_str = parts[3]
            
            bday = datetime.strptime(bday_str, '%d/%m/%Y')
            kyiv = pytz.timezone('Europe/Kiev')
            now = datetime.now(kyiv)
            bday_fix = _safe_replace(bday, year=now.year)   
            
            bday_kyiv = kyiv.localize(bday_fix if bday.year == 1900 else bday)
            next_bday_kyiv = _safe_replace(bday_kyiv, year=now.year)
            if next_bday_kyiv < now:
                next_bday_kyiv = _safe_replace(next_bday_kyiv, year=now.year + 1)

            if bday.year == 1900:
                title = f'{bday_kyiv.day} {self.months[bday_kyiv.month]}'
            else:
                title = f'{bday_kyiv.day} {self.months[bday_kyiv.month]} {bday_kyiv.year} року' 
            
            embed = disnake.Embed(
                title=title,
                color=disnake.Color.magenta()
            )

            embed.add_field(name='Іменинник(ця):', value=inter.author.mention, inline=False)

            if bday.year != 1900:
                years_old = now.year - bday.year
                if now.month < bday.month or (now.month == bday.month and now.day < bday.day):
                    years_old -= 1
                embed.add_field(name='Вік:', value=f'{years_old}', inline=False)  

            embed.add_field(name='Наступний день народження:', value=disnake.utils.format_dt(next_bday_kyiv, 'R'), inline=False)
            embed.set_author(name=self.bot.user.display_name, icon_url=self.bot.user.display_avatar.url)
            embed.set_thumbnail(url=inter.author.display_avatar.url)  

            await self.bday_channel.send(embed=embed)

            next_bday_kyiv = next_bday_kyiv.astimezone(pytz.utc)
            next_bday_kyiv = _safe_replace(next_bday_kyiv, day=bday.day, hour=0, minute=0, second=0, microsecond=0)
            if next_bday_kyiv.day == now.day:
                next_bday_kyiv = next_bday_kyiv.replace(year=now.year)
            await self.collection.update_one({'_id': inter.author.id}, {'$set': {'bday': next_bday_kyiv}}, upsert=True)

            next_bday_kyiv = next_bday_kyiv.replace(tzinfo=None)
            self.bdays.append({'_id': inter.author.id, 'bday': next_bday_kyiv})

            await inter.response.edit_message(content='✅ Дата народження була встановлена!', components=[])
        elif inter.component.custom_id.startswith(f'cancel_set_bday_{inter.author.id}'):
            await inter.response.edit_message(content='🛑 Встановлення дати народження скасовано', components=[])

    @commands.Cog.listener('on_button_click')
    async def remove_bday(self, inter: disnake.MessageInteraction):
        if inter.component.custom_id.startswith(f'delete_bday_{inter.author.id}'):
            parts = inter.component.custom_id.split('_')
            user: disnake.User = await self.bot.get_or_fetch_user(parts[3])
            user_id = user.id
            
            self.bdays = [u_id for u_id in self.bdays if u_id['_id'] != user_id]
            await self.collection.update_one({'_id': user_id}, {'$set': {'bday': None}})
            
            
            async for message in self.bday_channel.history():
                if message.embeds and message.embeds[0].fields[0].value == user.mention:
                    await message.delete()
                    await inter.response.edit_message("✅ День народження було видалено!", components=[])
                    return
            await inter.response.edit_message("❌ День народження не знайдено в каналі, але в базі даних було видалено", components=[])            
        elif inter.component.custom_id == f'cancel_bday{inter.author.id}':
            await inter.response.edit_message(content="🛑 Видалення дати народження скасовано", components=[])

    @tasks.loop(seconds=2)
    async def check_bday(self):
        try:
            kyiv = pytz.timezone('Europe/Kiev')
            now = datetime.now(kyiv)
            congrats = []

            for user in self.bdays:
                bday = user['bday']
                bday = bday.astimezone(kyiv)
                bday = bday.replace(hour=0, minute=0, second=0, microsecond=0)
                if bday.month == now.month and bday.day == now.day and bday.year == now.year:
                    congrats.append(user['_id'])
                    bday = bday.astimezone(pytz.utc)
                    next_bday = _safe_replace(bday, year=now.year + 1, day=now.day, hour=0, minute=0, second=0, microsecond=0)
                    await self.collection.update_one({'_id': user['_id']}, {'$set': {'bday': next_bday}})
                    next_bday = next_bday.replace(tzinfo=None)
                    user['bday'] = next_bday

            if len(congrats) < 1:
                return
        
            else:
                await asyncio.sleep(3)
                for id in congrats:
                    member: disnake.Member = self.bot.guild.get_member(id)
                    if member is None:
                        user: disnake.User = await self.bot.get_or_fetch_user(id)
                        description = f'**Сьогодні день народження у {user.mention} ({user.display_name}). Нажаль, цього користувача немає на сервері, але давайте скуштуємо за нього (неї) шматочок тортика! 🎊**'
                        mention = user.mention
                    else:
                        description = f'**Сьогодні у {member.mention} день народження! Давайте побажаємо йому (їй) всього самого найкращого! Вітаємо! 🎊**'    
                        mention = member.mention
                
                    thumbnail = 'https://i.pinimg.com/originals/a3/f1/86/a3f186387eb5237d79bd9b520c681ada.gif'
                
                    embed = disnake.Embed(
                        title=f'🎉 З днем народження! 🎉',
                        description=description,
                        color=disnake.Color.purple()
                    )
                    embed.set_author(name=self.bot.user.display_name, icon_url=self.bot.user.display_avatar.url)
                    embed.set_thumbnail(url=thumbnail)
                    await self.svitlicia.send(content=self.bday_ping.mention + ' ' + mention, embed=embed)
            
                for member in congrats:
                    mem = self.bot.guild.get_member(member)
                    if mem is None:
                        mem = await self.bot.get_or_fetch_user(member)
                    async for message in self.bday_channel.history():
                        if message.embeds and message.embeds[0].fields[0].value == mem.mention:
                            if len(message.embeds[0].fields) == 2:
                                next_bday = _safe_replace(now, year=now.year + 1, day=now.day, hour=0, minute=0, second=0, microsecond=0)
                                message.embeds[0].set_field_at(1, name='Наступний день народження:', value=disnake.utils.format_dt(next_bday, 'R'), inline=False)
                            elif len(message.embeds[0].fields) == 3:
                                born_year = int(message.embeds[0].title.split(' ')[-2])
                                years_old = now.year - born_year
                                message.embeds[0].set_field_at(1, name='Вік:', value=f'{years_old}', inline=False)
                                next_bday = _safe_replace(now, year=now.year + 1, day=now.day, hour=0, minute=0, second=0, microsecond=0)
                                message.embeds[0].set_field_at(2, name='Наступний день народження:', value=disnake.utils.format_dt(next_bday, 'R'), inline=False)
                            await message.edit(embed=message.embeds[0])
        except Exception as e:
            print(f'check_bday error: {e}')

    @tasks.loop(minutes=5)
    async def check_avatar(self):
        try:
            async for message in self.bday_channel.history():
                if message.embeds:
                    for embed in message.embeds:
                        if embed.thumbnail:
                            thumbnail_url = embed.thumbnail.url
                            member_mention = embed.fields[0].value
                            member_id = int(member_mention.strip('<@!>'))
                            member = self.bot.guild.get_member(member_id)
                        
                            if member is None:
                                member = await self.bot.get_or_fetch_user(member_id)
                        
                            if member:
                                new_thumbnail_url = member.display_avatar.url
                                if new_thumbnail_url == thumbnail_url:
                                    continue
                                embed.set_thumbnail(url=new_thumbnail_url)
                                await message.edit(embed=embed)
        
            async for message in self.zhittya_gromady.history():
                if message.embeds:
                    for embed in message.embeds:
                        if embed.thumbnail:
                            thumbnail_url = embed.thumbnail.url
                            member_mention = embed.description
                            if member_mention:
                                member_mention = member_mention.split()[-1]
                                member_id = int(member_mention.strip('<@!>**'))
                                member = self.bot.guild.get_member(member_id)
                            
                                if member is None:
                                    member = await self.bot.get_or_fetch_user(member_id)
                            
                                if member:
                                    new_thumbnail_url = member.display_avatar.url
                                    if new_thumbnail_url == thumbnail_url:
                                        continue
                                    embed.set_thumbnail(url=new_thumbnail_url)
                                    await message.edit(embed=embed)
        except Exception as e:
            print(f'check_avatar error: {e}')

def setup(bot):
    bot.add_cog(Bday(bot))