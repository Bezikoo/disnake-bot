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
        self.warned_members = {}
        self.check_survey.start()

    @tasks.loop(minutes=1)
    async def check_survey(self):
        now = datetime.datetime.now(datetime.timezone.utc)
        members = [m for m in self.guest.members]
        for member in members:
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
                        icon_url=self.bot.guild.icon.url,
                        url='<INVITE_URL>'
                    )
                    try:
                        await member.send(embed=embed)
                    except disnake.Forbidden:
                        print(f'{member.display_name} has DMs closed')
                    self.warned_members[member.id] = now

            if member.joined_at + datetime.timedelta(minutes=120) < now:
                await member.kick(reason='Не заповнена анкета')
                if member.id in self.warned_members:
                    del self.warned_members[member.id]

def setup(bot: commands.InteractionBot):
    bot.add_cog(SurveyCheck(bot))