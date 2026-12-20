import asyncio
import html
import re
from urllib.parse import urlparse

import aiohttp
import disnake
import yt_dlp
from disnake.ext import commands

YDL_OPTIONS = {
    'format': 'bestaudio/best',
    'noplaylist': True,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch1',
}
FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn',
}
# платформи з DRM: звук звідти взяти не можна, тому шукаємо трек за назвою на YouTube
SEARCH_BY_TITLE_HOSTS = ('spotify.com', 'music.apple.com', 'deezer.com', 'music.yandex', 'tidal.com', 'music.amazon')


def _meta(page: str, prop: str) -> str:
    match = re.search(r'<meta[^>]+property="%s"[^>]+content="([^"]*)"' % prop, page)
    return html.unescape(match.group(1)).strip() if match else ''


def _search_query(title: str, description: str) -> str:
    # Spotify: description = "Виконавець · Альбом · Song · Рік" — беремо лише виконавця
    if '·' in description:
        return f'{title} {description.split("·")[0].strip()}'
    return title


def _extract(query: str) -> dict:
    with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
        info = ydl.extract_info(query, download=False)
    if 'entries' in info:
        info = info['entries'][0]
    return info


class Music(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot
        self.queues: dict[int, list[dict]] = {}
        self.current: dict[int, dict] = {}
        # два одночасні /play не мають підключатися до войсу двічі
        self.start_lock = asyncio.Lock()

    async def resolve(self, url: str) -> dict:
        host = urlparse(url).netloc.lower()
        query = url
        if any(h in host for h in SEARCH_BY_TITLE_HOSTS):
            async with aiohttp.ClientSession(headers={'User-Agent': 'Mozilla/5.0'}) as session:
                async with session.get(url) as response:
                    page = await response.text()
            title = _meta(page, 'og:title')
            if not title:
                raise ValueError('Не вдалося отримати назву треку з посилання')
            query = f'ytsearch1:{_search_query(title, _meta(page, "og:description"))}'
        info = await asyncio.to_thread(_extract, query)
        return {'title': info.get('title', 'Без назви'), 'webpage_url': info.get('webpage_url') or info.get('url')}

    async def play_next(self, guild: disnake.Guild):
        vc: disnake.VoiceClient = guild.voice_client
        queue = self.queues.get(guild.id, [])
        if vc is None or not vc.is_connected():
            self.queues.pop(guild.id, None)
            self.current.pop(guild.id, None)
            return
        if not queue:
            self.current.pop(guild.id, None)
            await vc.disconnect()
            return

        track = queue.pop(0)
        # ставимо одразу, щоб паралельний /play додав трек у чергу, а не запустив другий плеєр
        self.current[guild.id] = track
        try:
            # посилання на потік живе кілька годин, тому беремо його безпосередньо перед відтворенням
            info = await asyncio.to_thread(_extract, track['webpage_url'])
            source = await disnake.FFmpegOpusAudio.from_probe(info['url'], **FFMPEG_OPTIONS)
        except Exception as e:
            print(f'Music error ({track["title"]}): {e}')
            await track['channel'].send(f'❌ Не вдалося відтворити **{track["title"]}**, пропускаю')
            return await self.play_next(guild)

        vc.play(source, after=lambda error: self.after_track(guild, error))
        await track['channel'].send(f'🎶 Зараз грає: **{track["title"]}** (замовив(ла) {track["requester"].mention})')

    def after_track(self, guild: disnake.Guild, error):
        if error:
            print(f'Music player error: {error}')
        asyncio.run_coroutine_threadsafe(self.play_next(guild), self.bot.loop)

    def busy(self, guild: disnake.Guild) -> bool:
        vc = guild.voice_client
        return vc is not None and vc.is_connected() and (vc.is_playing() or vc.is_paused() or guild.id in self.current)

    async def active_voice(self, inter: disnake.GuildCommandInteraction) -> disnake.VoiceClient | None:
        vc: disnake.VoiceClient = inter.guild.voice_client
        if vc is None or not vc.is_connected():
            await inter.response.send_message('❌ Бот зараз нічого не грає', ephemeral=True)
            return None
        return vc

    @commands.slash_command(name='play', description='Увімкнути музику за посиланням')
    async def play(self, inter: disnake.GuildCommandInteraction, url: str):
        """
        Parameters
        ----------
        url: Посилання (YouTube, SoundCloud, Spotify, Apple Music тощо)
        """
        # якщо музика вже грає, трек просто йде в чергу — бути у войсі для цього не обов'язково
        if not self.busy(inter.guild) and (inter.author.voice is None or inter.author.voice.channel is None):
            return await inter.response.send_message('❌ Спочатку зайди в голосовий канал', ephemeral=True)

        await inter.response.defer()
        try:
            track = await self.resolve(url)
        except Exception as e:
            print(f'Music resolve error ({url}): {e}')
            return await inter.edit_original_response('❌ Не вдалося знайти трек за цим посиланням')

        track['channel'] = inter.channel
        track['requester'] = inter.author

        async with self.start_lock:
            # черга береться під локом: /stop або вихід бота з войсу могли її видалити
            queue = self.queues.setdefault(inter.guild.id, [])
            # стан перевіряємо ще раз: поки шукали трек, попередній міг закінчитись
            if self.busy(inter.guild):
                queue.append(track)
                return await inter.edit_original_response(f'➕ Додано в чергу (#{len(queue)}): **{track["title"]}**')

            if inter.author.voice is None or inter.author.voice.channel is None:
                return await inter.edit_original_response('❌ Спочатку зайди в голосовий канал')

            channel = inter.author.voice.channel
            vc: disnake.VoiceClient = inter.guild.voice_client
            if vc is None or not vc.is_connected():
                vc = await channel.connect()
            elif vc.channel != channel:
                await vc.move_to(channel)

            queue.append(track)
            await inter.edit_original_response(f'✅ Додано: **{track["title"]}**')
            await self.play_next(inter.guild)

    @commands.slash_command(name='pause', description='Поставити музику на паузу')
    async def pause(self, inter: disnake.GuildCommandInteraction):
        vc = await self.active_voice(inter)
        if vc is None:
            return
        if not vc.is_playing():
            return await inter.response.send_message('❌ Зараз нічого не грає', ephemeral=True)
        vc.pause()
        await inter.response.send_message('⏸ Пауза')

    @commands.slash_command(name='resume', description='Продовжити відтворення')
    async def resume(self, inter: disnake.GuildCommandInteraction):
        vc = await self.active_voice(inter)
        if vc is None:
            return
        if not vc.is_paused():
            return await inter.response.send_message('❌ Музика не на паузі', ephemeral=True)
        vc.resume()
        await inter.response.send_message('▶️ Продовжую')

    @commands.slash_command(name='skip', description='Пропустити поточний трек')
    async def skip(self, inter: disnake.GuildCommandInteraction):
        vc = await self.active_voice(inter)
        if vc is None:
            return
        # stop() викликає after_track, який запускає наступний трек з черги
        vc.stop()
        await inter.response.send_message('⏭ Пропущено')

    @commands.slash_command(name='stop', description='Зупинити музику, очистити чергу і вийти з войсу')
    async def stop(self, inter: disnake.GuildCommandInteraction):
        vc = await self.active_voice(inter)
        if vc is None:
            return
        self.queues.pop(inter.guild.id, None)
        self.current.pop(inter.guild.id, None)
        await vc.disconnect()
        await inter.response.send_message('⏹ Музику зупинено, бот вийшов з войсу')

    @commands.slash_command(name='queue', description='Показати чергу треків')
    async def queue(self, inter: disnake.GuildCommandInteraction):
        current = self.current.get(inter.guild.id)
        queue = self.queues.get(inter.guild.id, [])
        if current is None and not queue:
            return await inter.response.send_message('📭 Черга порожня', ephemeral=True)

        embed = disnake.Embed(title='🎶 Черга', color=disnake.Color.blurple())
        if current is not None:
            embed.add_field(name='Зараз грає:', value=current['title'], inline=False)
        if queue:
            lines = [f'**{i}.** {track["title"]}' for i, track in enumerate(queue[:10], start=1)]
            if len(queue) > 10:
                lines.append(f'…і ще {len(queue) - 10}')
            embed.add_field(name='Далі:', value='\n'.join(lines), inline=False)
        await inter.response.send_message(embed=embed)

    @commands.Cog.listener('on_voice_state_update')
    async def on_bot_voice_leave(self, member: disnake.Member, before: disnake.VoiceState, after: disnake.VoiceState):
        # бота вигнали з войсу вручну — чистимо чергу
        if member.id == self.bot.user.id and before.channel is not None and after.channel is None:
            self.queues.pop(member.guild.id, None)
            self.current.pop(member.guild.id, None)


def setup(bot: commands.InteractionBot):
    bot.add_cog(Music(bot))
