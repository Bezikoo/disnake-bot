import disnake
from disnake.ext import commands
from dotenv import load_dotenv
import os
from config import Guild
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv()

bot = commands.InteractionBot(intents=disnake.Intents.all())

async def db():
    bot.cluster = AsyncIOMotorClient(os.environ['MDB_LINK'])
    bot.db = bot.cluster['ds-server']
    print('✔️ Successfully connected to MDB')


for root, dirs, files in os.walk("cogs"):
    if 'modals' in root.split(os.sep):
        continue
    for file in files:
        if file == 'paginator.py' or file == 'errors.py' or file == 'fixdt.py':
            continue
        if file.endswith('.py'):
            extension = os.path.join(root, file).replace('\\', '.').replace('/', '.')
            extension = extension[:-3]
            bot.load_extension(extension)

@bot.event
async def on_ready():
    bot.guild = bot.get_guild(Guild.guild)
    await bot.change_presence(activity=disnake.Activity(name='custom', type=disnake.ActivityType.custom, state='🍻 Кому пива?'))
    print(f'🤖 Successfully logged in as {bot.user.name}') 

bot.loop.create_task(db())
bot.run(os.environ['TOKEN'])
