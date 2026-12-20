import disnake
from disnake.ext import commands, tasks
import typing
from config import Levelup, Misc, Channels
import random
from pymongo import UpdateOne
from datetime import datetime, timedelta
from motor import motor_asyncio
import pytz
import asyncio

class LevelUp(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.member_cache = {}
        self.db_member_cache = {}

    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.cd = commands.CooldownMapping.from_cooldown(Levelup.rate, Levelup.per, commands.BucketType.member)        
        self.collection: motor_asyncio.AsyncIOMotorCollection = self.bot.db['members']
        self.notify_channel = self.bot.guild.get_channel(Levelup.notify_channel)
        if not self.update_database.is_running():
            self.update_database.start()
        if not self.daily_check.is_running():
            self.daily_check.start()

        now = datetime.now()
        for voice_channel in self.bot.guild.voice_channels:
            in_voice = []
            muted = []
            if voice_channel.category_id == Misc.categ_ignore:
                for member in voice_channel.members:
                    if member.id not in self.member_cache:
                        await self.add_to_cache(member.id)
                    self.member_cache[member.id]['to_pop'] = False
                continue

            for member in voice_channel.members:
                if not member.bot:
                    if member.id not in self.member_cache:
                        await self.add_to_cache(member.id)
                    self.member_cache[member.id]['to_pop'] = False
                if not (member.bot or member.voice.self_deaf or member.voice.deaf):
                    in_voice.append(member.id)
                if member.voice.self_mute or member.voice.mute:
                    muted.append(member.id)

            if len(in_voice) < Levelup.voice_min:
                continue
            else:
                for member_id in in_voice:
                    if member_id not in self.member_cache:
                        await self.add_to_cache(member_id)
                    if member_id not in muted:
                        self.member_cache[member_id]['voice_time'] = now

        for stage_channel in self.bot.guild.stage_channels:
            in_voice = []
            muted = []            
            for member in stage_channel.members:
                if not member.bot:
                    if member.id not in self.member_cache:
                        await self.add_to_cache(member.id)
                    self.member_cache[member.id]['to_pop'] = False
                if not (member.bot or member.voice.self_deaf or member.voice.deaf):
                    in_voice.append(member.id)
                if member.voice.self_mute or member.voice.mute or member.voice.suppress:
                    muted.append(member.id)

            if len(in_voice) < Levelup.voice_min:
                continue
            else:
                for member_id in in_voice:
                    if member_id not in self.member_cache:
                        await self.add_to_cache(member_id)
                    if member_id not in muted:
                        self.member_cache[member_id]['voice_time'] = now
        
    async def add_to_cache(self, member_id):
        self.member_cache[member_id] = {
            'xp': 0.0, 
            'messages': 0, 
            'voice': 0.0, 
            'voice_time': None, 
            'to_pop': True
        }

    async def add_to_db_cache(self, member_id):
        result = await self.collection.find_one(
            {
                '_id': member_id
            },
            {
                '_id': 0, 'level': 1, 'xp': 1, 'levelup_notify': 1
            }
        )
        if result is not None:
            self.db_member_cache[member_id] = result
        else:
            await self.create_document(member_id)
            self.db_member_cache[member_id] = {'level': 1, 'xp': 0.0, 'levelup_notify': True}
    
    async def voice_calc(self, member_id, stop_timer):
        start_timer = self.member_cache[member_id]['voice_time']
        duration = (stop_timer - start_timer).total_seconds()
        xp_gained = round((duration / 60) * Levelup.voice_xp, 1)
        self.member_cache[member_id]['xp'] += xp_gained
        self.member_cache[member_id]['voice'] += duration

    async def format_voice_time(self, seconds):
        parts = []
        hours = int(seconds) // 3600
        if hours > 0:
            parts.append(f"{hours} год. ")
        minutes = (int(seconds) % 3600) // 60
        if minutes > 0:
            parts.append(f"{minutes} хв. ")
        seconds = int(seconds) % 60
        if seconds > 0:
            parts.append(f"{seconds} сек. ")
        return ' '.join(parts) if parts else '0 сек.'    

    async def get_ratelimit(self, message: disnake.Message) -> typing.Optional[int]:
        if len(message.content) < Levelup.len or message.attachments:
            return None
        bucket = self.cd.get_bucket(message)
        return bucket.update_rate_limit()
    
    async def create_document(self, member_id):
        await self.collection.insert_one(
            {
                '_id': member_id,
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
        
    async def check_levelup(self, member_id):
        if member_id not in self.db_member_cache:
            await self.add_to_db_cache(member_id)

        db_cache = self.db_member_cache[member_id]

        if member_id in self.member_cache:
            xp = int(db_cache['xp'] + self.member_cache[member_id]['xp'])
        else:
            xp = int(db_cache['xp'])

        current_level = db_cache['level']
        new_level = current_level
        while True:
            required_xp = int(Levelup.base * round((new_level**Levelup.multiplier), 1))
            if xp < required_xp:
                break
            new_level +=1

        if new_level > current_level:
            await self.collection.update_one({'_id': member_id}, {'$set': {'level': new_level}})
            self.db_member_cache[member_id]['level'] = new_level
            await self.levelup_notify(member_id, new_level)

    async def levelup_notify(self, member_id, level):
        notify = self.db_member_cache[member_id]['levelup_notify']
        member = self.bot.guild.get_member(member_id)
        if member is None:
            return
        if notify:
            message = member.mention
        else:
            message = None
        embed = disnake.Embed(
            title='Новий рівень! 🎉',
            color=disnake.Colour.from_rgb(18, 255, 255),
            description=f'{member.mention} отримав(ла) **{level}** рівень! Вітаю!'
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_author(name=self.bot.user.display_name, icon_url=self.bot.user.display_avatar.url)
        embed.set_footer(text='Набридли згадування? Вимкни командою "/levelup notify"')

        await self.notify_channel.send(content=message, embed=embed)

    @commands.slash_command(name='levelup')
    async def levelup(self, inter: disnake.GuildCommandInteraction):
        pass

    @commands.cooldown(1, 3, commands.BucketType.user)
    @levelup.sub_command(name='notify', description='Увімкнути/вимкнути сповіщення про новий рівень')
    async def notify(self, inter: disnake.GuildCommandInteraction, value: bool):
        member_id = inter.author.id
        await self.collection.update_one(
            {'_id': member_id},
            {'$set': {'levelup_notify': value}}
        )
        await inter.response.send_message(f'✅ Сповіщення про новий рівень {"**увімкнено**" if value else "**вимкнено**"}', ephemeral=True)
        
    @commands.Cog.listener()
    async def on_message(self, message: disnake.Message):
        if message.author.bot:
            return
        if isinstance(message.channel, disnake.DMChannel):
            return
        
        member_id = message.author.id      
        ratelimit = await self.get_ratelimit(message)
        if member_id not in self.member_cache:
            await self.add_to_cache(member_id)        
        if message.channel.category_id != Misc.categ_ignore:
            if ratelimit is None:
                if len(message.content) >= Levelup.len or message.attachments or message.stickers:
                    self.member_cache[member_id]['xp'] += random.randint(Levelup.min, Levelup.max)
                    await self.check_levelup(member_id)        
        self.member_cache[member_id]['messages'] += 1

    @commands.cooldown(1, 3, commands.BucketType.user)
    @commands.slash_command(name='rank', description='Переглянути рівень учасника')
    async def rank(self, inter: disnake.GuildCommandInteraction, member: disnake.Member = None):
        """
        Parameters
        ----------
        member: Учасник
        """        
        if member is None:
            member = inter.author

        if member.bot:
            return await inter.response.send_message('❌ Боти не мають рівнів!', ephemeral=True)
        
        await inter.response.defer()

        member_id = member.id

        member_data = await self.collection.find_one(
            {
                '_id': member_id
            },
            {
                'level': 1, 'xp': 1, 'messages': 1, 'voice': 1, 'candies': 1
            }
        )

        if member_id in self.member_cache and self.member_cache[member_id]['voice_time'] is not None:
            stop_timer = datetime.now()
            await self.voice_calc(member_id, stop_timer)
            self.member_cache[member_id]['voice_time'] = datetime.now()

        if member_data:
            voice_formatted = await self.format_voice_time(member_data['voice'] + self.member_cache.get(member_id, {}).get('voice', 0.0))
            member_data = {
                'level': member_data['level'],
                'xp': member_data['xp'] + self.member_cache.get(member_id, {}).get('xp', 0.0),
                'messages': member_data['messages'] + self.member_cache.get(member_id, {}).get('messages', 0),
                'voice': voice_formatted,
                'candies': member_data.get('candies', 0)
            }
            await self.check_levelup(member_id)

        else:
            member_data = {
                'level': 1,
                'xp': self.member_cache.get(member_id, {}).get('xp', 0.0),
                'messages': self.member_cache.get(member_id, {}).get('messages', 0),
                'voice': self.member_cache.get(member_id, {}).get('voice', '0 сек.'),
                'candies': 0
            }
                

        embed = disnake.Embed(
            title='Картка рівня',
            description=member.mention,
            color=disnake.Colour.from_rgb(47, 49, 54)
        )
        required_xp = int(Levelup.base * round((member_data['level']**Levelup.multiplier), 1))

        embed.add_field(name='', value=f'**🆙 Рівень: **{member_data['level']}', inline=False)
        embed.add_field(name='', value=f"**📈 XP: **{int(member_data['xp'])} / {required_xp}", inline=False)
        embed.add_field(name='', value=f'**{Levelup.emoji} Бутербродів: **{member_data['candies']}', inline=False)
        embed.add_field(name='', value=f'**💬 Повідомлень: **{member_data['messages']}', inline=False)
        embed.add_field(name='', value=f'**🔊 У войсах: **{member_data['voice']}', inline=False)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_image(url='https://cdn-longterm.mee6.xyz/plugins/embeds/images/418382286317158410/6025542471766313b1572390ee17c9949ea6bac50e3fe5360d7e84e57b0180a8.gif')
        await inter.edit_original_response(embed=embed)

    @commands.Cog.listener('on_voice_state_update')
    async def join(self, member: disnake.Member, before: disnake.VoiceState, after: disnake.VoiceState):
        if before.channel is None and after.channel is not None:
            if after.channel.category_id == Misc.categ_ignore:
                if member.id not in self.member_cache:
                    await self.add_to_cache(member.id)
                self.member_cache[member.id]['to_pop'] = False
                return

            now = datetime.now()
            if member.id not in self.member_cache:
                await self.add_to_cache(member.id)
            self.member_cache[member.id]['to_pop'] = False
            in_voice = []
            muted = []
            
            for m in after.channel.members:
                if not (m.bot or m.voice.self_deaf or m.voice.deaf):
                    in_voice.append(m.id)
                if m.voice.mute or m.voice.self_mute or m.voice.suppress:
                    muted.append(m.id)

            if len(in_voice) < Levelup.voice_min:
                return
            
            else:
                for m_id in in_voice:
                    if m_id not in self.member_cache:
                        await self.add_to_cache(m_id)
                    if m_id not in muted:
                        if self.member_cache[m_id]['voice_time'] is None:
                            self.member_cache[m_id]['voice_time'] = now

    @commands.Cog.listener('on_voice_state_update')
    async def leave(self, member: disnake.Member, before: disnake.VoiceState, after: disnake.VoiceState):
        if before.channel and after.channel is None:
            member_id = member.id
            now = datetime.now()
            if member_id not in self.member_cache:
                await self.add_to_cache(member_id)

            if self.member_cache[member_id]['voice_time'] is not None:
                await self.voice_calc(member_id, now)
                self.member_cache[member_id]['voice_time'] = None
                self.member_cache[member_id]['to_pop'] = True
            else:
                self.member_cache[member_id]['to_pop'] = True
                if self.member_cache[member_id]['messages'] == 0 and self.member_cache[member_id]['voice'] == 0.0 and self.member_cache[member_id]['xp'] == 0.0:
                    self.member_cache.pop(member_id)

            if before.channel.members:
                in_voice = []
                muted = []
                for m in before.channel.members:
                    if not (m.bot or m.voice.self_deaf or m.voice.deaf):
                        in_voice.append(m.id)
                    if m.voice.mute or m.voice.self_mute or m.voice.suppress:
                        muted.append(m.id)

                if len(in_voice) < Levelup.voice_min:
                    for m_id in in_voice:
                        if m_id not in self.member_cache:
                            await self.add_to_cache(m_id)
                        if m_id not in muted:
                            if self.member_cache[m_id]['voice_time'] is not None:
                                await self.voice_calc(m_id, now)
                                self.member_cache[m_id]['voice_time'] = None

    @commands.Cog.listener('on_voice_state_update')
    async def switch(self, member: disnake.Member, before: disnake.VoiceState, after: disnake.VoiceState):
        if before.channel and after.channel and before.channel != after.channel:
            if member.id not in self.member_cache:
                await self.add_to_cache(member.id)
            if after.channel.category_id == Misc.categ_ignore:
                if self.member_cache[member.id]['voice_time'] is not None:
                    await self.voice_calc(member.id, datetime.now())
                    self.member_cache[member.id]['voice_time'] = None

            now = datetime.now()
            member_id = member.id            
            in_voice = []
            muted = []
            
            if after.channel.category_id != Misc.categ_ignore:
                for m in after.channel.members:
                    if not (m.bot or m.voice.self_deaf or m.voice.deaf):
                        in_voice.append(m.id)
                    if m.voice.mute or m.voice.self_mute or m.voice.suppress:
                        muted.append(m.id)

                if len(in_voice) < Levelup.voice_min:
                    if self.member_cache[member_id]['voice_time'] is not None:
                        await self.voice_calc(member_id, now)
                        self.member_cache[member_id]['voice_time'] = None
                else:
                    for m_id in in_voice:
                        if m_id not in self.member_cache:
                            await self.add_to_cache(m_id)
                        if m_id not in muted:
                            if self.member_cache[m_id]['voice_time'] is None:
                                self.member_cache[m_id]['voice_time'] = now

            if before.channel.members:
                in_voice = []
                muted = []
                for m in before.channel.members:
                    if not (m.bot or m.voice.self_deaf or m.voice.deaf):
                        in_voice.append(m.id)
                    if m.voice.mute or m.voice.self_mute or m.voice.suppress:
                        muted.append(m.id)
                
                if len(in_voice) < Levelup.voice_min:
                    for m_id in in_voice:
                        if m_id not in self.member_cache:
                            await self.add_to_cache(m_id)
                        if m_id not in muted:
                            if self.member_cache[m_id]['voice_time'] is not None:
                                await self.voice_calc(m_id, now)
                                self.member_cache[m_id]['voice_time'] = None

    @commands.Cog.listener('on_voice_state_update')
    async def mute_deaf(self, member: disnake.Member, before: disnake.VoiceState, after: disnake.VoiceState):
        if before.channel == after.channel:
            if after.channel.category_id == Misc.categ_ignore:
                return
            now = datetime.now()
            member_id = member.id
            if member_id not in self.member_cache:
                await self.add_to_cache(member_id)

            if member.voice.self_deaf or member.voice.self_mute or member.voice.deaf or member.voice.mute or member.voice.suppress:
                if self.member_cache[member_id]['voice_time'] is not None:
                    await self.voice_calc(member_id, now)
                    self.member_cache[member_id]['voice_time'] = None  

            in_voice = []
            muted = []
            for m in after.channel.members:
                if not (m.bot or m.voice.self_deaf or m.voice.deaf):
                    in_voice.append(m.id)
                if m.voice.mute or m.voice.self_mute or m.voice.suppress:
                    muted.append(m.id)

            if len(in_voice) < Levelup.voice_min:
                for m_id in in_voice:
                    if m_id not in self.member_cache:
                        await self.add_to_cache(m_id)
                    if m_id not in muted:
                        if self.member_cache[m_id]['voice_time'] is not None:
                            await self.voice_calc(m_id, now)
                            self.member_cache[m_id]['voice_time'] = None
            else:
                for m_id in in_voice:
                    if m_id not in self.member_cache:
                        await self.add_to_cache(m_id)
                    if m_id not in muted:
                        if self.member_cache[m_id]['voice_time'] is None:
                            self.member_cache[m_id]['voice_time'] = now

    @commands.Cog.listener('on_message')
    async def message(self, message: disnake.Message):
        if message.author.bot or message.channel.id != Misc.bot_channel:
            return
        
        if message.mentions and Levelup.emoji in message.content:
            now = datetime.now()
            count = 0
            bulk_operations = []

            for member in message.mentions:
                if member.bot or member.id == message.author.id:
                    continue

                elif count < 5:
                    bulk_operations.append(
                        UpdateOne(
                            {'_id': member.id},
                            {
                                '$inc': {
                                    'candies': 1
                                },
                                '$setOnInsert': {
                                    'level': 1,
                                    'xp': 0.0,
                                    'messages': 0,
                                    'voice': 0.0,
                                    'levelup_notify': True,
                                    'candies_cd': None
                                }
                            }, upsert=True
                        )
                    )
                    count += 1

                else:
                    break

            if count == 0:
                return

            author = await self.collection.find_one(
                {
                    '_id': message.author.id
                },
                {
                    'candies_cd': 1
                }
            )

            if author is not None:
                cd = author.get('candies_cd', None)

            else:
                await self.create_document(message.author.id)
                cd = None
                    
            if cd is not None and (now - cd).total_seconds() < 600:
                return

            await self.collection.update_one(
                {'_id': message.author.id},
                {
                    '$set': {
                        'candies_cd': now
                    },
                    '$setOnInsert': {
                        'level': 1,
                        'xp': 0.0,
                        'messages': 0,
                        'voice': 0.0,
                        'levelup_notify': True,
                    }
                }, upsert=True
            )

            if bulk_operations:
                await self.collection.bulk_write(bulk_operations)

    @commands.Cog.listener('on_raw_reaction_add')
    async def reaction(self, payload: disnake.RawReactionActionEvent):
        member = payload.member
        if member is None or member.bot:
            return
        if payload.emoji.name != Levelup.emoji:
            return
        channel = self.bot.get_channel(payload.channel_id)
        if channel is None:
            return
        try:
            message: disnake.Message = await channel.fetch_message(payload.message_id)
        except disnake.NotFound:
            return    
        if message.author.bot or message.author.id == member.id:
            return
        
        now = datetime.now()

        author = await self.collection.find_one(
            {
                '_id': member.id
            },
            {
                'candies_cd': 1
            }
        )
        if author is not None:
            cd = author.get('candies_cd', None)

        else:
            await self.create_document(member.id)
            cd = None
                
        if cd is not None:
            if (now - cd).total_seconds() < 600:
                return

        await self.collection.update_one(
            {'_id': message.author.id},
            {
                '$inc': {
                    'candies': 1
                },
                '$setOnInsert': {
                    'level': 1,
                    'xp': 0.0,
                    'messages': 0,
                    'voice': 0.0,
                    'levelup_notify': True,
                    'candies_cd': None
                },
            }, upsert=True
        )

        await self.collection.update_one(
            {'_id': member.id},
            {
                '$set': {
                    'candies_cd': now
                },
                '$setOnInsert': {
                    'level': 1,
                    'xp': 0.0,
                    'messages': 0,
                    'voice': 0.0,
                    'levelup_notify': True,
                }
            }, upsert=True
        )

        
        

            

    @tasks.loop(seconds=90)
    async def update_database(self):
        try:
            if not self.member_cache:
                return

            bulk_operations = []
            member_ids = list(self.member_cache.keys())
            now = datetime.now()
            for member_id in member_ids:
                if member_id not in self.member_cache:
                    continue
                if self.member_cache[member_id]['voice_time'] is not None:
                    await self.voice_calc(member_id, now)
                    self.member_cache[member_id]['voice_time'] = now
                    needs_check = True
                else:
                    needs_check = self.member_cache[member_id]['voice'] > 0.0
                if needs_check:
                    # a failed levelup notify must not abort the loop and drop already-reset XP
                    try:
                        await self.check_levelup(member_id)
                    except Exception as e:
                        print(f'check_levelup error for {member_id}: {e}')
                if member_id not in self.member_cache:
                    continue

                bulk_operations.append(
                    UpdateOne(
                        {'_id': member_id},
                        {
                            '$inc': {
                                'xp': self.member_cache.get(member_id, {}).get('xp', 0.0),
                                'messages': self.member_cache.get(member_id, {}).get('messages', 0),
                                'voice': self.member_cache.get(member_id, {}).get('voice', 0.0),
                                'daily.xp': self.member_cache.get(member_id, {}).get('xp', 0.0),
                                'daily.messages': self.member_cache.get(member_id, {}).get('messages', 0),
                                'daily.voice': self.member_cache.get(member_id, {}).get('voice', 0.0)
                            },
                            '$setOnInsert': {
                                'level': 1,
                                'levelup_notify': True
                            }
                        }, upsert=True
                    )
                )

                if self.member_cache[member_id]['to_pop'] is True:
                    self.member_cache.pop(member_id)
                else:
                    self.member_cache[member_id]['voice'] = 0.0
                    self.member_cache[member_id]['xp'] = 0.0
                    self.member_cache[member_id]['messages'] = 0
                    
            if bulk_operations:    
                await self.collection.bulk_write(bulk_operations)

            self.db_member_cache.clear()
        except Exception as e:
            print(f'update_database error: {e}')


    @tasks.loop(seconds=1)
    async def daily_check(self):
        try:
            kyiv = pytz.timezone('Europe/Kiev')
            now = datetime.now(kyiv)
            if now.hour == 0 and now.minute == 0:
                config = await self.collection.find_one({'_id': 'config'}, {'_id': 1, 'daily_date': 1})
                if config is None or not config.get('daily_date'):
                    due = True
                else:
                    due = now > kyiv.localize(config['daily_date'])
                if due:
                    await self.update_database()
                    documents = await self.collection.find({'daily': {'$exists': True}}, {'daily': 1, '_id': 1}).sort('daily.xp', -1).limit(5).to_list(None)
                    if len(documents) < 1:
                        await asyncio.sleep(60)
                        return
                    embed = disnake.Embed(
                        title='🏆 Топ 5 найактивніших за добу',
                        color=disnake.Color.orange(),
                        timestamp=now
                    )
                    pos = 1
                    top_three = {1: '🥇', 2: '🥈', 3: '🥉'}            
                    for mem in documents:
                        if mem['daily']['xp'] == 0.0 and mem['daily']['messages'] == 0 and mem['daily']['voice'] == 0.0:
                            continue
                        member = self.bot.guild.get_member(mem['_id'])
                        if member is not None:
                            emoji = top_three.get(pos, '')
                            embed.add_field(name='', value=f"{emoji} **#{pos} {member.mention}**\n**XP:** {int(mem['daily']['xp'])} | 💬 {mem['daily']['messages']} | 🔊 {await self.format_voice_time(mem['daily']['voice'])}", inline=False)
                            pos += 1
                    embed.set_thumbnail(url=self.bot.guild.icon.url if self.bot.guild.icon else None)
                    embed.set_image(url='https://cdn-longterm.mee6.xyz/plugins/embeds/images/418382286317158410/6025542471766313b1572390ee17c9949ea6bac50e3fe5360d7e84e57b0180a8.gif')
                    channel = self.bot.guild.get_channel(Channels.svitlicia)
                    if embed.fields:
                        await channel.send(embed=embed)

                    now = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
                    await self.collection.update_one({'_id': 'config'}, {'$set': {'daily_date': now}}, upsert=True)
                    await self.collection.update_many({}, {
                        '$set': {
                            'daily.xp': 0.0,
                            'daily.messages': 0,
                            'daily.voice': 0.0
                        }
                    })

                    await asyncio.sleep(60)
        except Exception as e:
            print(f'daily_check error: {e}')

def setup(bot):
    bot.add_cog(LevelUp(bot))