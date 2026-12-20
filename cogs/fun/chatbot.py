from dotenv import load_dotenv
import os
import disnake
from disnake.ext import commands
from openai import AsyncOpenAI, APIError
import random
from config import Misc, Admins

load_dotenv()

class ChatBot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = AsyncOpenAI(
        api_key=os.environ['LLAMA_KEY'],
        base_url=Misc.llm_base_url,
        )

        self.curse_words = [<CURSE_WORDS>]
        self.answer = [<ANSWERS>]

    @commands.Cog.listener('on_message')
    async def message(self, msg: disnake.Message):
        if msg.author.bot:
            return
        if msg.content == '' or msg.content.startswith('https://') or msg.content.startswith('http://') or msg.channel.category_id == Misc.categ_ignore or (msg.content.startswith(':') and msg.content.endswith(':')):
            return
        if self.bot.user in msg.mentions:
            for word in self.curse_words:
                if word.lower() in msg.content.lower().split():
                    if msg.author.id == Admins.wildpants:
                        return
                    else:
                        await msg.reply(random.choice(self.answer))
                        await msg.author.timeout(reason=f'Образив(ла) Шинкарочку (by: {self.bot.user.id})', duration=300)
                    return
        ref = msg.reference.resolved if msg.reference else None
        reply_to_bot = isinstance(ref, disnake.Message) and ref.author.id == self.bot.user.id
        if self.bot.user in msg.mentions or reply_to_bot or random.random() <= Misc.gpt_chance:
            content = msg.content.replace(f'<@{self.bot.user.id}>', '').replace(f'<@!{self.bot.user.id}>', '').strip()
            if content == '':
                return
            try:
                async with msg.channel.typing():
                    response = await self.client.chat.completions.create(
                        model=Misc.llm_model,
                        messages=[
                            {
                                "role": "system",
                                "content": <PROMPT>,
                            },
                            {
                                "role": "user",
                                "content": content
                            },
                        ],
                        temperature=0.5,
                        max_tokens=300,
                        reasoning_effort='low',
                    )

                resp = response.choices[0].message.content if response and response.choices else None
            except APIError as e:
                print(f'LLM error: {e}')
                return

            if not resp:
                return
            await msg.reply(resp)

    @commands.Cog.listener('on_member_update')
    async def on_remove_timeout(self, before: disnake.Member, after: disnake.Member):
        if before._communication_disabled_until != after._communication_disabled_until and after._communication_disabled_until is None:
            try:
                audit_logs = await after.guild.audit_logs(limit=50, action=disnake.AuditLogAction.member_update).flatten()
                if audit_logs:
                    for log in audit_logs:
                        if log.action == disnake.AuditLogAction.member_update:
                            if before._communication_disabled_until != after._communication_disabled_until and after._communication_disabled_until is None:
                                if log.reason == f'Образив(ла) Шинкарочку (by: {self.bot.user.id})':
                                    member: disnake.Member = self.bot.guild.get_member(log.target.id)
                                    await member.timeout(reason='Образив(ла) Шинкарочку', duration=300)
                                    break
            except Exception as e:
                print(f"Error fetching audit log for timeout: {e}")

    @commands.Cog.listener('on_message_edit')
    async def edit(self, before: disnake.Message, after: disnake.Message):
        if before.author.bot:
            return
        if self.bot.user in after.mentions:
            for word in self.curse_words:
                if word.lower() in after.content.lower().split():
                    if after.author.id == Admins.wildpants:
                        return
                    else:    
                        await after.reply(random.choice(self.answer))
                        await after.author.timeout(reason=f'Образив(ла) Шинкарочку (by: {self.bot.user.id})', duration=300)
                    
        


def setup(bot):
    bot.add_cog(ChatBot(bot))       