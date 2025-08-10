import discord
from discord.ext import commands, tasks
from discord import app_commands, Role, TextChannel
import sqlite3
import random
import math
import datetime

class SeviyeSistemiCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = sqlite3.connect('luckmc_bot.db')
        self.cursor = self.db.cursor()
        self._setup_database()
        self.message_cooldowns = {}
        self.grant_voice_xp_task.start()

    def _setup_database(self):
        self.cursor.execute('CREATE TABLE IF NOT EXISTS levels (guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, level INTEGER DEFAULT 0, xp INTEGER DEFAULT 0, PRIMARY KEY (guild_id, user_id))')
        self.cursor.execute('CREATE TABLE IF NOT EXISTS level_roles (guild_id INTEGER NOT NULL, level_required INTEGER NOT NULL, role_id INTEGER NOT NULL, PRIMARY KEY (guild_id, level_required))')
        self.cursor.execute('CREATE TABLE IF NOT EXISTS level_settings (guild_id INTEGER PRIMARY KEY, channel_id INTEGER)')
        self.db.commit()

    def cog_unload(self):
        self.grant_voice_xp_task.cancel()

    def get_xp_for_level(self, level: int) -> int:
        return 5 * (level**2) + 50 * level + 100

    def _get_tier_multiplier(self, member: discord.Member) -> float:
        reduction_per_tier = 0.05 
        self.cursor.execute("SELECT level_required, role_id FROM level_roles WHERE guild_id = ? ORDER BY level_required DESC", (member.guild.id,))
        level_roles = self.cursor.fetchall()
        
        highest_tier_level = 0
        for level_req, role_id in level_roles:
            role = member.guild.get_role(role_id)
            if role and role in member.roles:
                highest_tier_level = level_req
                break
        
        if highest_tier_level == 0:
            return 1.0

        tier = highest_tier_level / 5
        multiplier = 1.0 - (tier * reduction_per_tier)
        return max(0.25, multiplier)

    async def grant_xp(self, message_or_member, amount: int):
        if isinstance(message_or_member, discord.Message):
            author = message_or_member.author
            guild = message_or_member.guild
        else:
            author = message_or_member
            guild = message_or_member.guild

        user_id = author.id
        guild_id = guild.id
        multiplier = self._get_tier_multiplier(author)
        final_xp_amount = round(amount * multiplier)
        if final_xp_amount < 1:
            final_xp_amount = 1
        
        self.cursor.execute("SELECT level, xp FROM levels WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))
        result = self.cursor.fetchone()

        if not result:
            current_level, current_xp = 0, 0
            self.cursor.execute("INSERT INTO levels (guild_id, user_id, level, xp) VALUES (?, ?, ?, ?)", (guild_id, user_id, 0, 0))
        else:
            current_level, current_xp = result

        new_xp = current_xp + final_xp_amount
        xp_needed = self.get_xp_for_level(current_level)

        new_level = current_level
        while new_xp >= xp_needed:
            new_level += 1
            new_xp -= xp_needed 
            xp_needed = self.get_xp_for_level(new_level)
            await self.handle_level_up(author, new_level)

        self.cursor.execute("UPDATE levels SET level = ?, xp = ? WHERE guild_id = ? AND user_id = ?", (new_level, new_xp, guild_id, user_id))
        self.db.commit()

    async def handle_level_up(self, member: discord.Member, new_level: int):
        guild_id = member.guild.id
        self.cursor.execute("SELECT channel_id FROM level_settings WHERE guild_id = ?", (guild_id,))
        result = self.cursor.fetchone()
        if result and result[0]:
            channel = self.bot.get_channel(result[0])
            if channel:
                try: await channel.send(f"🎉 Tebrikler {member.mention}, **Seviye {new_level}** oldun!")
                except discord.Forbidden: print(f"Hata: {channel.name} kanalına seviye atlama mesajı gönderme izni yok.")
        if new_level % 5 == 0:
            self.cursor.execute("SELECT role_id FROM level_roles WHERE guild_id = ? AND level_required = ?", (guild_id, new_level))
            role_result = self.cursor.fetchone()
            if role_result and role_result[0]:
                new_role = member.guild.get_role(role_result[0])
                if new_role:
                    try:
                        previous_level = new_level - 5
                        if previous_level > 0:
                            self.cursor.execute("SELECT role_id FROM level_roles WHERE guild_id = ? AND level_required = ?", (guild_id, previous_level))
                            prev_role_result = self.cursor.fetchone()
                            if prev_role_result:
                                prev_role = member.guild.get_role(prev_role_result[0])
                                if prev_role and prev_role in member.roles: await member.remove_roles(prev_role, reason="Seviye atladı.")
                        await member.add_roles(new_role, reason=f"Seviye {new_level} ödülü.")
                    except discord.Forbidden: print(f"Hata: {member.name} kullanıcısına rol verme izni yok.")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild: return
        user_id = message.author.id
        now = datetime.datetime.now()
        cooldown_time = self.message_cooldowns.get(user_id)
        
        if cooldown_time and (now - cooldown_time).total_seconds() < 30:
            return
        
        self.message_cooldowns[user_id] = now
        await self.grant_xp(message, random.randint(7, 12))

    @tasks.loop(minutes=1)
    async def grant_voice_xp_task(self):
        for guild in self.bot.guilds:
            for vc in guild.voice_channels:
                for member in vc.members:
                    if not member.bot and not member.voice.afk and not member.voice.self_deaf and not member.voice.self_mute:
                        await self.grant_xp(member, random.randint(3, 6))

    @grant_voice_xp_task.before_loop
    async def before_voice_xp_task(self):
        await self.bot.wait_until_ready()

    seviye_setup = app_commands.Group(name="setupseviye", description="Seviye sistemi kurulum komutları.", default_permissions=discord.Permissions(manage_guild=True))

    @seviye_setup.command(name="kanal", description="Seviye atlama mesajlarının gönderileceği kanalı ayarlar.")
    async def set_level_channel(self, interaction: discord.Interaction, kanal: TextChannel):
        self.cursor.execute("INSERT OR REPLACE INTO level_settings (guild_id, channel_id) VALUES (?, ?)", (interaction.guild.id, kanal.id))
        self.db.commit()
        await interaction.response.send_message(f"✅ Seviye atlama mesajları artık {kanal.mention} kanalına gönderilecek.", ephemeral=True)

    @seviye_setup.command(name="rol-ekle", description="Belirli bir seviyeye ulaşınca verilecek rolü ayarlar.")
    @app_commands.describe(seviye="Rolün verileceği seviye (5, 10, 15... gibi 5'in katı olmalı).", rol="Verilecek rol.")
    async def add_level_role(self, interaction: discord.Interaction, seviye: app_commands.Range[int, 5, 80], rol: Role):
        if seviye % 5 != 0:
            return await interaction.response.send_message("❌ Seviye 5'in katı olmalıdır (5, 10, 15, ..., 80).", ephemeral=True)
        self.cursor.execute("INSERT OR REPLACE INTO level_roles (guild_id, level_required, role_id) VALUES (?, ?, ?)", (interaction.guild.id, seviye, rol.id))
        self.db.commit()
        await interaction.response.send_message(f"✅ **Seviye {seviye}** için ödül rolü {rol.mention} olarak ayarlandı.", ephemeral=True)

    @seviye_setup.command(name="rol-sil", description="Bir seviyenin ödül rolünü kaldırır.")
    async def remove_level_role(self, interaction: discord.Interaction, seviye: app_commands.Range[int, 5, 80]):
        self.cursor.execute("DELETE FROM level_roles WHERE guild_id = ? AND level_required = ?", (interaction.guild.id, seviye))
        self.db.commit()
        await interaction.response.send_message(f"✅ **Seviye {seviye}** için ayarlanmış ödül rolü kaldırıldı.", ephemeral=True)

    @app_commands.command(name="seviye", description="Kendi seviyenizi veya başka bir üyenin seviyesini gösterir.")
    @app_commands.describe(üye="Seviyesini görmek istediğiniz üye (isteğe bağlı).")
    async def level(self, interaction: discord.Interaction, üye: discord.Member = None):
        target_user = üye or interaction.user
        self.cursor.execute("SELECT level, xp FROM levels WHERE guild_id = ? AND user_id = ?", (interaction.guild.id, target_user.id))
        result = self.cursor.fetchone()
        if not result: level, xp = 0, 0
        else: level, xp = result
        xp_needed = self.get_xp_for_level(level)
        progress = (xp / xp_needed) * 100 if xp_needed > 0 else 0
        embed = discord.Embed(title=f"🏆 {target_user.display_name} Seviye Bilgisi", color=discord.Color.blue())
        embed.set_thumbnail(url=target_user.display_avatar.url)
        embed.add_field(name="Seviye", value=f"**{level}**", inline=True)
        embed.add_field(name="Tecrübe Puanı (XP)", value=f"**{xp}** / {xp_needed}", inline=True)
        progress_bar = "█" * int(progress / 10) + "─" * (10 - int(progress / 10))
        embed.add_field(name="Sonraki Seviyeye İlerleme", value=f"`[{progress_bar}]` %{progress:.2f}", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="liderlik", description="Sunucunun seviye sıralamasını gösterir.")
    async def leaderboard(self, interaction: discord.Interaction):
        self.cursor.execute("SELECT user_id, level, xp FROM levels WHERE guild_id = ? ORDER BY level DESC, xp DESC LIMIT 10", (interaction.guild.id,))
        results = self.cursor.fetchall()
        embed = discord.Embed(title=f"🏆 {interaction.guild.name} Liderlik Tablosu", color=discord.Color.gold())
        desc = ""
        for i, row in enumerate(results, 1):
            user_id, level, xp = row
            user = self.bot.get_user(user_id)
            user_name = user.name if user else f"ID: {user_id}"
            desc += f"**{i}.** {user_name} - **Seviye {level}** ({xp} XP)\n"
        if not desc: desc = "Sıralamada henüz kimse yok."
        embed.description = desc
        await interaction.response.send_message(embed=embed)

async def setup(bot: commands.Bot):
    await bot.add_cog(SeviyeSistemiCog(bot))