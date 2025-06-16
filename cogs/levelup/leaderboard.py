import disnake
from disnake.ext import commands
from motor import motor_asyncio
from cogs.levelup.paginator import Menu
from config import Levelup

class Leaderboard(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.collection: motor_asyncio.AsyncIOMotorCollection = self.bot.db['members']
        levelup_cog = self.bot.get_cog('LevelUp')
        self.member_cache: dict = levelup_cog.member_cache

    async def format_voice_time(self, seconds):
        parts = []
        hours = int(seconds) // 3600
        minutes = (int(seconds) % 3600) // 60
        seconds = int(seconds) % 60

        if hours > 0:
            parts.append(f"{hours}:")
        parts.append(f"{minutes:02}:")
        parts.append(f"{seconds:02}")

        return ''.join(parts)

    @commands.cooldown(1, 10, commands.BucketType.guild)
    @commands.slash_command(name='top', description='Переглянути таблицю рівнів')

    async def top(self, inter: disnake.GuildCommandInteraction, by: str = commands.param(choices=[
            'level',
            'messages',
            'voice',
            'sandwich'
        ])):
            
        """
        Parameters
        ----------
        by: Критерій сортування
        """
        await inter.response.defer()
        match by:
            case 'level':
                sort_by = 'xp'
                desc = '**ТОП загальний**'
            case 'messages':
                sort_by = 'messages'
                desc = '**ТОП по повідомленням**'
            case 'voice':
                sort_by = 'voice'
                desc = '**ТОП по войсу**'
            case 'sandwich':
                sort_by = 'candies'
                desc = '**ТОП по бутербродам**'
        
        query = {
            '$or': [
                {'xp': {'$gt': 0}},
                {'messages': {'$gt': 0}},
                {'voice': {'$gt': 0}},
                {'candies': {'$gt': 0}}
            ]
        }
        
        result = await self.collection.find(query).sort([(sort_by, -1), ('xp', -1)]).to_list(None)
        
        filtered_result = [member for member in result if inter.guild.get_member(member['_id'])]
        if len(filtered_result) <= 10:
            embed = disnake.Embed(title="👑 Таблиця лідерів", description=desc)
            embed.set_thumbnail(url=inter.guild.icon.url)
            pos = 1
            top_three = {1: '🥇', 2: '🥈', 3: '🥉'}
            for member in filtered_result:
                m = inter.guild.get_member(member['_id'])
                emoji = top_three.get(pos, '')
                level = member['level']
                xp = member['xp'] + self.member_cache.get(member['_id'], {}).get('xp', 0.0)
                messages = member['messages']
                voice = await self.format_voice_time(member['voice'])
                candies = member.get('candies', 0)
                embed.add_field(name='', value=f"{emoji} **#{pos} {m.mention}**\n**Рівень:** {level} | **XP:** {int(xp)} | {Levelup.emoji} {candies} | 💬 {messages} | 🔊 {voice}", inline=False)
                embed.set_image(url='https://cdn-longterm.mee6.xyz/plugins/embeds/images/418382286317158410/6025542471766313b1572390ee17c9949ea6bac50e3fe5360d7e84e57b0180a8.gif')
                pos += 1
            await inter.edit_original_response(embed=embed)
        else:
            embeds = []
            pages = [filtered_result[i:i + 10] for i in range(0, len(filtered_result), 10)]
            pos = 1
            top_three = {1: '🥇', 2: '🥈', 3: '🥉'}
            for page in pages:
                embed = disnake.Embed(title="👑 Таблиця лідерів", description=desc)
                embed.set_thumbnail(url=inter.guild.icon.url)
                for member in page:
                    m = inter.guild.get_member(member['_id'])
                    emoji = top_three.get(pos, '')
                    level = member['level']
                    xp = member['xp'] + self.member_cache.get(member['_id'], {}).get('xp', 0.0)
                    messages = member['messages']
                    voice = await self.format_voice_time(member['voice'])
                    candies = member.get('candies', 0)
                    embed.add_field(name='', value=f"{emoji} **#{pos} {m.mention}**\n**Рівень:** {level} | **XP:** {int(xp)} | {Levelup.emoji} {candies} | 💬 {messages} | 🔊 {voice}", inline=False)
                    embed.set_image(url='https://cdn-longterm.mee6.xyz/plugins/embeds/images/418382286317158410/6025542471766313b1572390ee17c9949ea6bac50e3fe5360d7e84e57b0180a8.gif')
                    pos += 1
                embeds.append(embed)
            view = Menu(embeds)
            message = await inter.edit_original_response(embed=embeds[0], view=view)
            view.message = message
            view.author_id = inter.author.id    

def setup(bot):
    bot.add_cog(Leaderboard(bot))