# Private Multipurpose Discord Bot

> **Зміни у цьому форку**
> - **Інвайти:** бот приписував вхід не тому адміну (пам'ятав старі видалені одноразові інвайти). Тепер рахується лише реально використаний інвайт, а вхід логується завжди.
> - **Чатбот:** стара модель на aimlapi (`Meta-Llama-3.1-405B-Instruct-Turbo`) вже не працює, тому бот мовчить. Модель і адреса винесені в `config.Misc` — замініть на робочі. Помилки API тепер видно в консолі, бот відповідає на згадку та reply.
> - **Стабільність:** фонові задачі (щоденний топ, дні народження, автокік, кеш інвайтів) зупинялись назавжди після першої помилки або reconnect. Тепер не падають; виправлено кінець місяця і 29 лютого.
> - **Музика (нове):** `/play <посилання>` — бот заходить у войс того, хто викликав команду. YouTube/SoundCloud грають напряму; Spotify, Apple Music, Deezer тощо — трек шукається на YouTube за назвою (DRM). Також `/pause`, `/resume`, `/skip`, `/queue`, `/stop` (зупинка й вихід із войсу). Потрібен FFmpeg на сервері.
> - **Дрібне:** кулдаун бутербродів тепер на того, хто дає; правильний модератор у логах бан/тайм-аут; довгі повідомлення більше не ламають лог; `.gitignore` для `.env`.
>
> Потрібно ввімкнути **Message Content intent** і дати боту **Manage Server** + **View Audit Log**.

This unfinished bot was used some time ago on a private server shared by my friends and me. Despite being incomplete, it offers some (occasionally not-so-useful) features. The bot uses a MongoDB database for data storage.
### Leveling System
The bot calculates EXP based on your activity in text channels, threads, forums, etc. Additionally, it can track voice activity by measuring the time spent in voice channels or on stages.

It includes customizable settings for:
- Base EXP + multiplier formula
- EXP per message
- Message rate (messages per second) that counts toward EXP gain
- Minimum number of members in a voice channel required to start gaining EXP
- EXP per minute for voice activity

The bot features a leaderboard and rank cards (embeds). It also has a system similar to [Juniper](https://docs.juniper.bot/en/features/ranking/#cookie-box) bot’s "cookies," but instead uses "sandwiches."

### Moderation functionality
- Ban
- Unban
- Kick
- Timeout
- Untimeout
- Message clearing
- Modal for verifying newcomers
- Listener to kick inactive users who didn't complete the join survey
- Verification command to complete the verification process and grant access to the rest of the server
- Extensive logging

### Fun
- Send direct messages to members through the bot
- Birthday system with automatic congratulations on members' birthdays
- Random responses using LLaMA
- Random reactions to members' messages
- Dropdown menu to assign custom roles

### Misc
- Avatar command
- Clan menu (sort of)
