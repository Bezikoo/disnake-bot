import disnake
from disnake.utils import format_dt
from disnake.ext import commands, tasks
import datetime
from config import Roles

class SurveyCheck(commands.Cog):
    def __init__(self, bot: commands.InteractionBot):
        self.bot = bot

    @commands.Cog.listener('on_ready')
    async def ready(self):    
        self.guest = self.bot.guild.get_role(Roles.guest)
        if not hasattr(self, 'warned_members'):
            self.warned_members = {}
        if not self.check_survey.is_running():
            self.check_survey.start()

    @tasks.loop(minutes=1)
    async def check_survey(self):
        try:
            now = datetime.datetime.now(datetime.timezone.utc)
            members = [m for m in self.guest.members]
            for member in members:
                if member.joined_at is None:
                    continue
                if member.joined_at + datetime.timedelta(minutes=90) < now:
                    if member.id not in self.warned_members:
                        time = datetime.datetime.now() + datetime.timedelta(minutes=30)
                        embed = disnake.Embed(
                            title='Привіт!',
                            description=f'Ти ще не заповнив анкету <MESSAGE_ID>. Якщо ти цього не зробиш, тебе буде кікнуто {format_dt(time, "R")}',
                            color=disnake.Colour.red()
                        )
                        embed.set_author(
                            name=self.bot.guild.name,
                            icon_url=self.bot.guild.icon.url if self.bot.guild.icon else None,
                            url='<INVITE_URL>'
                        )
                        try:
                            await member.send(embed=embed)
                        except disnake.Forbidden:
                            print(f'{member.display_name} has DMs closed')
                        self.warned_members[member.id] = now

                if member.joined_at + datetime.timedelta(minutes=120) < now:
                    try:
                        await member.kick(reason='Не заповнена анкета')
                        self.warned_members.pop(member.id, None)
                    except disnake.HTTPException as e:
                        print(f'Failed to kick {member.display_name}: {e}')
        except Exception as e:
            print(f'check_survey error: {e}')

def setup(bot: commands.InteractionBot):
    bot.add_cog(SurveyCheck(bot))