import disnake
from disnake.ext import commands, tasks
from config import Invites
from typing import Dict
import datetime
from config import Channels

class Logs(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot
        self.invite_dict: Dict[str, disnake.Invite] = {}


    @tasks.loop(minutes=5)
    async def check_invites(self):
        for code, invite in self.invite_dict.copy().items():
            if invite.code not in [invite.code for invite in await self.bot.guild.invites()]:
                self.invite_dict.pop(code, None)


    @commands.Cog.listener('on_ready')
    async def ready(self):
        self.joinRemove = self.bot.guild.get_channel(Channels.joinRemove)
        self.inviteLogs = self.bot.guild.get_channel(Channels.inviteLogs)
        self.logs = self.bot.guild.get_channel(Channels.logs)
        self.voiceLogs = self.bot.guild.get_channel(Channels.voiceLogs)
        invites = await self.bot.guild.invites()
        self.invite_dict = {invite.code: invite for invite in invites}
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
        if invite.max_uses != 1:
            self.invite_dict.pop(invite.code, None)


    @commands.Cog.listener()
    async def on_member_join(self, member: disnake.Member):
        invites_before = self.invite_dict.copy()
        invites_after = await self.bot.guild.invites()
        after_invite_dict = {invite.code: invite for invite in invites_after}

        for code, invite in invites_before.items():
            if code not in after_invite_dict or invite.uses < after_invite_dict[code].uses:
                color = disnake.Color.green()
                if code == Invites.disboard:
                    description = f'**{member.mention} приєднався(лась) до сервера через [Disboard](https://disboard.org/)**'
                elif code == Invites.myserver:
                    description = f'**{member.mention} приєднався(лась) до сервера через [MyServer](https://myserver.gg/)**'
                elif code == Invites.discordserver:
                    description = f'**{member.mention} приєднався(лась) до сервера через [DiscordServer](https://discordserver.info/)**'
                elif code == Invites.serverdiscord:
                    description = f'**{member.mention} приєднався(лась) до сервера через [ServerDiscord](https://server-discord.com/)**'
                else:
                    description = f'**{member.mention} був(ла) запрошений(а) {invite.inviter.mention}**'
                    color = disnake.Color.blurple()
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
                embed.add_field(name='Інвайт:', value=f'[{code}](https://discord.gg/{code})', inline=False)
                embed.add_field(
                    name='',
                    value=f'🕒 Акаунт створено: {disnake.utils.format_dt(member.created_at, "R")}'
                )
                await self.joinRemove.send(embed=embed)

                if invite.max_uses == 1:
                    self.invite_dict.pop(code, None)
                else:
                    self.invite_dict[code] = after_invite_dict[code]
                break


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
                    if entry.user.bot and '(by: ' in entry.reason:
                        mod = f'<@{entry.reason.split('(by: ')[1].replace(')', '')}>'
                    else:
                        mod = entry.user.mention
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
                value=f'{before.content if before.content else " "}',
                inline=False
            )
            embed.add_field(
                name='**Після:**',
                value=f'{after.content if after.content else " "}',
                inline=False
            )

        if after.attachments:
            attachments_urls = '\n'.join([attachment.url for attachment in after.attachments])
            embed.add_field(
                name='Вкладення:',
                value=attachments_urls or "Без вкладень",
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
                value=f'{message.content}',
                inline=False
            )

        if message.attachments:
            attachments_urls = '\n'.join([attachment.url for attachment in message.attachments])
            embed.add_field(
                name='Вкладення:',
                value=attachments_urls,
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
    

    @commands.Cog.listener('on_member_update')
    async def member_timeout_update(self, before, after):
        if before._communication_disabled_until != after._communication_disabled_until and after._communication_disabled_until is not None and after._communication_disabled_until > disnake.utils.utcnow():
            try:
                audit_logs = await after.guild.audit_logs(limit=1, action=disnake.AuditLogAction.member_update).flatten()
                if audit_logs:
                    entry = audit_logs[0]
                    if entry.target.id == after.id:
                        moderator = entry.user
                    else:
                        moderator = "Unknown"
            except Exception as e:
                moderator = "Unknown"
                print(f"Error fetching audit log for timeout: {e}")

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
                value=f'{entry.reason.split("(by:")[0] if entry.reason else "-"}',
                inline=False
            )
            if entry.user.bot and '(by: ' in entry.reason:
                mod = f'<@{entry.reason.split('(by: ')[1].replace(')', '')}>'
            else:
                mod = entry.user.mention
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
            timestamp_str = disnake.utils.format_dt(disnake.utils.utcnow(), style='R')
            try:
                audit_logs = await after.guild.audit_logs(limit=1, action=disnake.AuditLogAction.member_update).flatten()
                if audit_logs:
                    entry = audit_logs[0]
                    if entry.target.id == after.id:
                        moderator = entry.user
                    else:
                        moderator = "Unknown"
            except Exception as e:
                moderator = "Unknown"
                print(f"Error fetching audit log for timeout: {e}")

            embed = disnake.Embed(
                color=disnake.Color.green(),
                description=f'**{after.mention} був(ла) завчасно звільнений(а) з тайм-ауту**',
                timestamp=disnake.utils.utcnow()
            )
            if entry.user.bot and '(by: ' in entry.reason:
                mod = f'<@{entry.reason.split('(by: ')[1].replace(')', '')}>'
            else:
                mod = entry.user.mention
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
        audit = await guild.audit_logs(limit=1, action=disnake.AuditLogAction.ban).flatten()
        if audit:
            entry = audit[0]
            embed = disnake.Embed(
                color=disnake.Color.red(),
                description=f'**{user.mention} був(ла) забанений(а)**',
                timestamp=disnake.utils.utcnow()
            )
            embed.add_field(
                name='**Причина:**',
                value=entry.reason.split('(by:')[0] if entry.reason else '-',
                inline=False
            )
            if entry.user.bot and '(by: ' in entry.reason:
                mod = f'<@{entry.reason.split('(by: ')[1].replace(')', '')}>'
            else:
                mod = entry.user.mention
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
        else:
            pass


    @commands.Cog.listener('on_member_unban')
    async def member_unban(self, guild, user):
        audit = await guild.audit_logs(limit=1, action=disnake.AuditLogAction.unban).flatten()
        if audit:
            entry = audit[0]
            embed = disnake.Embed(
                color=disnake.Color.green(),
                description=f'**{user.mention} був(ла) розбанений(а)**',
                timestamp=disnake.utils.utcnow()
            )
            embed.add_field(
                name='**Причина:**',
                value=entry.reason.split('(by:')[0] if entry.reason else '-',
                inline=False
            )
            if entry.user.bot and '(by: ' in entry.reason:
                mod = f'<@{entry.reason.split('(by: ')[1].replace(')', '')}>'
            else:
                mod = entry.user.mention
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
        else:
            pass           

    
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