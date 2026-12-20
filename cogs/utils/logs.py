import asyncio
import disnake
from disnake.ext import commands, tasks
from config import Invites
from typing import Dict
import datetime
from config import Channels


def _moderator(entry) -> str:
    if entry.user.bot and entry.reason and '(by: ' in entry.reason:
        return f'<@{entry.reason.split('(by: ')[1].replace(')', '')}>'
    return entry.user.mention


def _trim(text, limit=1024) -> str:
    return text if len(text) <= limit else text[:limit - 1] + '…'


def _expired(invite, now) -> bool:
    max_age = getattr(invite, 'max_age', 0)
    created_at = getattr(invite, 'created_at', None)
    return bool(max_age and created_at and created_at + datetime.timedelta(seconds=max_age) < now)


def _match_invite(before: dict, after: dict, recently_deleted: dict, now):
    for code, cached in before.items():
        if code in after and after[code].uses > cached.uses:
            return code, cached
    # INVITE_DELETE for an exhausted invite may arrive after GUILD_MEMBER_ADD
    for code, cached in before.items():
        if code not in after and not _expired(cached, now) and cached.max_uses and cached.uses + 1 >= cached.max_uses:
            return code, cached
    for code, (cached, deleted_at) in recently_deleted.items():
        if (now - deleted_at).total_seconds() <= 15 and cached.max_uses and cached.uses + 1 >= cached.max_uses:
            return code, cached
    return None


class Logs(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot
        self.invite_dict: Dict[str, disnake.Invite] = {}
        self.recently_deleted: Dict[str, tuple] = {}
        self.join_lock = asyncio.Lock()


    @tasks.loop(minutes=5)
    async def check_invites(self):
        try:
            invites = await self.bot.guild.invites()
            self.invite_dict = {invite.code: invite for invite in invites}
            now = disnake.utils.utcnow()
            for code, (_, deleted_at) in self.recently_deleted.copy().items():
                if (now - deleted_at).total_seconds() > 60:
                    self.recently_deleted.pop(code, None)
        except Exception as e:
            print(f'check_invites error: {e}')


    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.joinRemove = self.bot.guild.get_channel(Channels.joinRemove)
        self.inviteLogs = self.bot.guild.get_channel(Channels.inviteLogs)
        self.logs = self.bot.guild.get_channel(Channels.logs)
        self.voiceLogs = self.bot.guild.get_channel(Channels.voiceLogs)
        invites = await self.bot.guild.invites()
        self.invite_dict = {invite.code: invite for invite in invites}
        if not self.check_invites.is_running():
            self.check_invites.start()



    @commands.Cog.listener()
    async def on_invite_create(self, invite: disnake.Invite):
        embed = disnake.Embed(
            title='Новий інвайт',
            description=f'**{invite.inviter.mention} створив(ла) інвайт [{invite.code}](https://discord.gg/{invite.code})**',
            color=disnake.Color.green(),
            timestamp=disnake.utils.utcnow()
        )
        embed.set_author(
            name=invite.inviter.display_name,
            icon_url=invite.inviter.display_avatar.url
        )
        embed.set_thumbnail(
            url=invite.inviter.display_avatar.url
        )
        if invite.max_uses == 0:
            value = 'Без ліміту'
        else:
            value = invite.max_uses    

        embed.add_field(
            name='Межа використань:',
            value=value,
        )
        if invite.max_age == 0:
            value = 'Необмежений'
        else:
            expire = disnake.utils.utcnow() + datetime.timedelta(seconds=invite.max_age)
            value = disnake.utils.format_dt(expire, style='R')
        embed.add_field(
            name='Закінчиться:',
            value=value,
        )
        await self.inviteLogs.send(embed=embed)
        self.invite_dict[invite.code] = invite


    @commands.Cog.listener()
    async def on_invite_delete(self, invite: disnake.Invite):
        embed = disnake.Embed(
            title='Видалення інвайту',
            description=f'**Інвайт [{invite.code}](https://discord.gg/{invite.code}) був видалений**',
            color=disnake.Color.red(),
            timestamp=disnake.utils.utcnow()
        )
        embed.set_author(
            name=self.bot.user.display_name,
            icon_url=self.bot.user.display_avatar.url
        )
        await self.inviteLogs.send(embed=embed)
        cached = self.invite_dict.pop(invite.code, None)
        if cached is not None:
            self.recently_deleted[invite.code] = (cached, disnake.utils.utcnow())


    @commands.Cog.listener()
    async def on_member_join(self, member: disnake.Member):
        async with self.join_lock:
            try:
                invites_after = await self.bot.guild.invites()
                after_invite_dict = {invite.code: invite for invite in invites_after}
                match = _match_invite(self.invite_dict, after_invite_dict, self.recently_deleted, disnake.utils.utcnow())
            except disnake.HTTPException as e:
                print(f'Error fetching invites on join: {e}')
                after_invite_dict = None
                match = None
            code = None
            color = disnake.Color.green()
            if match is not None:
                code, invite = match
                self.recently_deleted.pop(code, None)
                if code == Invites.disboard:
                    description = f'**{member.mention} приєднався(лась) до сервера через [Disboard](https://disboard.org/)**'
                elif code == Invites.myserver:
                    description = f'**{member.mention} приєднався(лась) до сервера через [MyServer](https://myserver.gg/)**'
                elif code == Invites.discordserver:
                    description = f'**{member.mention} приєднався(лась) до сервера через [DiscordServer](https://discordserver.info/)**'
                elif code == Invites.serverdiscord:
                    description = f'**{member.mention} приєднався(лась) до сервера через [ServerDiscord](https://server-discord.com/)**'
                else:
                    inviter = invite.inviter.mention if invite.inviter else 'невідомим'
                    description = f'**{member.mention} був(ла) запрошений(а) {inviter}**'
                    color = disnake.Color.blurple()
            else:
                description = f'**{member.mention} приєднався(лась) до сервера (інвайт не визначено)**'
                if 'VANITY_URL' in self.bot.guild.features:
                    try:
                        vanity = await self.bot.guild.vanity_invite()
                        code = vanity.code
                        description = f'**{member.mention} приєднався(лась) до сервера через персональне посилання**'
                    except Exception as e:
                        print(f'Vanity invite error: {e}')

            embed = disnake.Embed(
                description=description,
                color=color,
                timestamp=disnake.utils.utcnow()
            )
            embed.set_author(
                name=member.display_name, 
                icon_url=member.display_avatar.url
            )
            embed.set_thumbnail(
                url=member.display_avatar.url
            )
            if code is not None:
                embed.add_field(name='Інвайт:', value=f'[{code}](https://discord.gg/{code})', inline=False)
            embed.add_field(
                name='',
                value=f'🕒 Акаунт створено: {disnake.utils.format_dt(member.created_at, "R")}'
            )
            await self.joinRemove.send(embed=embed)

            if after_invite_dict is not None:
                self.invite_dict = after_invite_dict


    @commands.Cog.listener('on_member_remove')
    async def member_remove(self, member):
        try:
            audit_logs = await member.guild.audit_logs(limit=1, action=disnake.AuditLogAction.kick).flatten()
            if audit_logs:
                entry = audit_logs[0]
                if (disnake.utils.utcnow() - entry.created_at).total_seconds() < 5 and entry.target.id == member.id:
                    embed = disnake.Embed(
                        color=disnake.Color.from_rgb(255, 100, 169),
                        description=f'**{member.mention} був(ла) кікнутий(а)**',
                        timestamp=disnake.utils.utcnow()
                    )
                    embed.add_field(
                        name='**Причина:**',
                        value=entry.reason.split('(by:')[0] if entry.reason else '-',
                        inline=False
                    )
                    mod = _moderator(entry)
                    embed.add_field(
                        name='**Відповідальний(а):**',
                        value=mod,
                        inline=False
                    )
                    embed.set_author(
                        name=member.display_name,
                        icon_url=member.display_avatar.url
                    )
                    embed.set_thumbnail(
                        url=member.display_avatar.url
                    )
                    await self.logs.send(embed=embed)
        except Exception as e:
            print(f"Error checking audit logs: {e}")

        embed = disnake.Embed(
            color=disnake.Color.from_rgb(125, 29, 0),
            description=f'**{member.mention} покинув(ла) сервер**',
            timestamp=disnake.utils.utcnow()
        )
        embed.set_author(
            name=member.display_name,
            icon_url=member.display_avatar.url
        )
        embed.set_thumbnail(
            url=member.display_avatar.url
        )
        await self.joinRemove.send(embed=embed)      


    @commands.Cog.listener('on_voice_state_update')
    async def voice_update(self, member, before, after):
        if after.channel == before.channel:
            return
        if after.channel is None:
            text = f'вийшов(шла) з {before.channel.mention}'
            color = 125, 29, 0
        if before.channel is None:
            text = f'приєднався(лась) до {after.channel.mention}'
            color = 81, 216, 95
        if after.channel is not None and before.channel is not None:
            color = 66, 186, 186
            text = f'перейшов(шла) з {before.channel.mention} до {after.channel.mention}'

        embed = disnake.Embed(
            color=disnake.Color.from_rgb(*color),
            description=f'**{member.mention} {text}**',
            timestamp=disnake.utils.utcnow()
        )
        embed.set_author(
            name=member.display_name,
            icon_url=member.display_avatar.url
        )
        await self.voiceLogs.send(embed=embed)


    @commands.Cog.listener('on_message_edit')
    async def message_edit(self, before, after):
        if before.guild is None:
            return
        if before.author.bot or before.pinned != after.pinned:
            return
        if len(after.embeds) > len(before.embeds):
            return
        
        if isinstance(before.channel, disnake.Thread):
            channel_mention = f"{before.channel.mention}"
        else:
            channel_mention = before.channel.mention

        embed = disnake.Embed(
            color=disnake.Color.from_rgb(207, 167, 148),
            description=f'✏️ **{before.author.mention} відредагував(ла) повідомлення в {channel_mention}**',
            timestamp=disnake.utils.utcnow()
        )

        if before.content or after.content:
            embed.add_field(
                name='**До:**',
                value=_trim(before.content if before.content else " "),
                inline=False
            )
            embed.add_field(
                name='**Після:**',
                value=_trim(after.content if after.content else " "),
                inline=False
            )

        if after.attachments:
            attachments_urls = '\n'.join([attachment.url for attachment in after.attachments])
            embed.add_field(
                name='Вкладення:',
                value=_trim(attachments_urls or "Без вкладень"),
                inline=False
            )

        embed.set_author(
            name=before.author.display_name,
            icon_url=before.author.display_avatar.url
        )
        await self.logs.send(embed=embed)


    @commands.Cog.listener('on_message_delete')
    async def message_delete(self, message: disnake.Message):
        if message.author.bot or 'pinned a message to this channel' in message.system_content:
            return      

        if message.thread:
            channel_mention = message.thread.mention
            location_info = f'в {channel_mention} {message.channel.mention}'
        else:
            channel_mention = message.channel.mention
            location_info = f'в {channel_mention}'

        embed = disnake.Embed(
            color=disnake.Color.from_rgb(67, 67, 67),
            description=f'🗑 **Повідомлення від {message.author.mention} було видалено {location_info}**',
            timestamp=disnake.utils.utcnow()
        )

        if message.content:
            embed.add_field(
                name='Повідомлення:',
                value=_trim(message.content),
                inline=False
            )

        if message.attachments:
            attachments_urls = '\n'.join([attachment.url for attachment in message.attachments])
            embed.add_field(
                name='Вкладення:',
                value=_trim(attachments_urls),
                inline=False
            )

        embed.set_author(
            name=message.author.display_name,
            icon_url=message.author.display_avatar.url
        )

        await self.logs.send(embed=embed)

    @commands.Cog.listener('on_member_update')
    async def member_name_update(self, before, after):
        if before.display_name != after.display_name:
            embed = disnake.Embed(
                color=disnake.Color.from_rgb(204, 203, 117),
                description=f'**{before.mention} змінив(ла) нікнейм**',
                timestamp=disnake.utils.utcnow()
            )
            embed.add_field(
                name='До:',
                value=f'{before.display_name}',
                inline=False
            )
            embed.add_field(
                name='Після:',
                value=f'{after.display_name}',
                inline=False
            )
            embed.set_author(
                name=before.display_name,
                icon_url=before.display_avatar.url
            )
            await self.logs.send(embed=embed)

        if before.name != after.name:
            embed = disnake.Embed(
                color=disnake.Color.from_rgb(204, 203, 117),
                description=f'**{before.mention} змінив(ла) юзернейм**',
                timestamp=disnake.utils.utcnow()
            )
            embed.add_field(
                name='До:',
                value=f'{before.name}',
                inline=False
            )
            embed.add_field(
                name='Після:',
                value=f'{after.name}',
                inline=False
            )
            embed.set_author(
                name=before.name,
                icon_url=before.display_avatar.url
            )
            await self.logs.send(embed=embed)
    

    async def _find_entry(self, guild, action, target_id):
        try:
            audit_logs = await guild.audit_logs(limit=5, action=action).flatten()
            now = disnake.utils.utcnow()
            # recency check: an old entry for the same target would name the wrong moderator
            return next((e for e in audit_logs if e.target and e.target.id == target_id and (now - e.created_at).total_seconds() < 15), None)
        except Exception as e:
            print(f"Error fetching audit log: {e}")
            return None


    @commands.Cog.listener('on_member_update')
    async def member_timeout_update(self, before, after):
        if before._communication_disabled_until != after._communication_disabled_until and after._communication_disabled_until is not None and after._communication_disabled_until > disnake.utils.utcnow():
            entry = await self._find_entry(after.guild, disnake.AuditLogAction.member_update, after.id)

            timestamp_str = disnake.utils.format_dt(after._communication_disabled_until, style='R')

            embed = disnake.Embed(
                color=disnake.Color.orange(),
                description=f'**{after.mention} отримав(ла) тайм-аут**',
                timestamp=disnake.utils.utcnow()
            )
            embed.add_field(
                name='**Закінчиться:**',
                value=timestamp_str,
                inline=False
            )
            embed.add_field(
                name='**Причина:**',
                value=f'{entry.reason.split("(by:")[0] if entry and entry.reason else "-"}',
                inline=False
            )
            mod = _moderator(entry) if entry else 'Невідомо'
            embed.add_field(
                name='**Відповідальний(а):**',
                value=mod,
                inline=False
            )
            embed.set_author(
                name=after.display_name,
                icon_url=after.display_avatar.url
            )
            await self.logs.send(embed=embed)

        elif before._communication_disabled_until != after._communication_disabled_until and after._communication_disabled_until is None:
            entry = await self._find_entry(after.guild, disnake.AuditLogAction.member_update, after.id)

            embed = disnake.Embed(
                color=disnake.Color.green(),
                description=f'**{after.mention} був(ла) завчасно звільнений(а) з тайм-ауту**',
                timestamp=disnake.utils.utcnow()
            )
            mod = _moderator(entry) if entry else 'Невідомо'
            embed.add_field(
                name='**Відповідальний(а):**',
                value=mod,
                inline=False
            )
            embed.set_author(
                name=after.display_name,
                icon_url=after.display_avatar.url
            )
            await self.logs.send(embed=embed)

    @commands.Cog.listener('on_raw_bulk_message_delete')
    async def bulk_message_delete(self, payload: disnake.RawBulkMessageDeleteEvent):
        channel = self.bot.get_channel(payload.channel_id)
        count = len(payload.message_ids)

        embed = disnake.Embed(
            color=disnake.Color.red(),
            description=f'**Було видалено {str(count)} повідомлень в {channel.mention}**',
            timestamp=disnake.utils.utcnow()
        )
        embed.set_author(
            name=self.bot.user.display_name, 
            icon_url=self.bot.user.display_avatar.url
        )
        await self.logs.send(embed=embed)



    @commands.Cog.listener('on_member_ban')
    async def member_ban(self, guild, user):
        entry = await self._find_entry(guild, disnake.AuditLogAction.ban, user.id)
        embed = disnake.Embed(
            color=disnake.Color.red(),
            description=f'**{user.mention} був(ла) забанений(а)**',
            timestamp=disnake.utils.utcnow()
        )
        embed.add_field(
            name='**Причина:**',
            value=entry.reason.split('(by:')[0] if entry and entry.reason else '-',
            inline=False
        )
        mod = _moderator(entry) if entry else 'Невідомо'
        embed.add_field(
            name='**Відповідальний(а):**',
            value=mod,
            inline=False
        )
        embed.set_author(
            name=user.display_name,
            icon_url=user.display_avatar.url
        )
        embed.set_thumbnail(
            url=user.display_avatar.url
        )

        await self.logs.send(embed=embed)


    @commands.Cog.listener('on_member_unban')
    async def member_unban(self, guild, user):
        entry = await self._find_entry(guild, disnake.AuditLogAction.unban, user.id)
        embed = disnake.Embed(
            color=disnake.Color.green(),
            description=f'**{user.mention} був(ла) розбанений(а)**',
            timestamp=disnake.utils.utcnow()
        )
        embed.add_field(
            name='**Причина:**',
            value=entry.reason.split('(by:')[0] if entry and entry.reason else '-',
            inline=False
        )
        mod = _moderator(entry) if entry else 'Невідомо'
        embed.add_field(
            name='**Відповідальний(а):**',
            value=mod,
            inline=False
        )
        embed.set_author(
            name=user.display_name,
            icon_url=user.display_avatar.url
        )
        embed.set_thumbnail(
            url=user.display_avatar.url
        )

        await self.logs.send(embed=embed)


    @commands.Cog.listener('on_slash_command_completion')
    async def slash_command_exec(self, inter: disnake.ApplicationCommandInteraction):
        if inter.data.name == 'verify':

            embed = disnake.Embed(
                color=disnake.Color.brand_green(),
                description=f'{inter.author.mention} верифікував {inter.data.options[0].value.mention}!',
                timestamp=disnake.utils.utcnow()
            )
            embed.set_author(
                name=self.bot.user.display_name,
                icon_url=self.bot.user.display_avatar.url
            )
            embed.set_thumbnail(
                url=inter.data.options[0].value.display_avatar.url
            )

            await self.logs.send(embed=embed)

    
    @commands.Cog.listener('on_user_command_completion')
    async def verify(self, inter: disnake.ApplicationCommandInteraction):
        if inter.data.name == 'Verify':

            embed = disnake.Embed(
                color=disnake.Color.brand_green(),
                description=f'{inter.author.mention} верифікував {inter.data.target.mention}!',
                timestamp=disnake.utils.utcnow()
            )
            embed.set_author(
                name=self.bot.user.display_name,
                icon_url=self.bot.user.display_avatar.url
            )
            embed.set_thumbnail(
                url=inter.data.target.display_avatar.url
            )

            await self.logs.send(embed=embed)    
    
def setup(bot: commands.InteractionBot):
    bot.add_cog(Logs(bot))


if __name__ == '__main__':
    from types import SimpleNamespace as NS
    now = datetime.datetime.now(datetime.timezone.utc)
    ago = lambda sec: now - datetime.timedelta(seconds=sec)
    # admin B's single-use invite deleted manually long ago must not beat admin A's invite used 0 -> 1
    inv_a = NS(code='a', uses=0, max_uses=0)
    inv_b = NS(code='b', uses=0, max_uses=1)
    assert _match_invite({'a': inv_a}, {'a': NS(code='a', uses=1, max_uses=0)}, {'b': (inv_b, ago(30))}, now) == ('a', inv_a)
    # exhausted single-use invite just deleted is matched
    assert _match_invite({}, {}, {'b': (inv_b, ago(5))}, now) == ('b', inv_b)
    # stale deletion alone is not matched
    assert _match_invite({}, {}, {'b': (inv_b, ago(30))}, now) is None
    # exhausted single-use invite gone from guild before INVITE_DELETE arrived is matched
    assert _match_invite({'b': inv_b}, {}, {}, now) == ('b', inv_b)
    # single-use invite that expired by max_age (not used) is not matched
    inv_old = NS(code='c', uses=0, max_uses=1, max_age=60, created_at=ago(120))
    assert _match_invite({'c': inv_old}, {}, {}, now) is None
    print('ok')
