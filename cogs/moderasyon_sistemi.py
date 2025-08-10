import discord
from discord.ext import commands
from discord import app_commands
import sqlite3
import datetime
import re
import json
import os


def parse_duration(duration_str: str) -> datetime.timedelta:
    regex = re.compile(r'(\d+)([dDhHmMsS])')
    matches = regex.findall(duration_str.lower())
    if not matches:
        return None
    
    total_seconds = 0
    for value, unit in matches:
        value = int(value)
        if unit == 'd':
            total_seconds += value * 86400
        elif unit == 'h':
            total_seconds += value * 3600
        elif unit == 'm':
            total_seconds += value * 60
        elif unit == 's':
            total_seconds += value
            
    return datetime.timedelta(seconds=total_seconds)


class ModerasyonSistemi(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config_file = 'mod_config.json'
        self.config = self._load_config()
        self.db = sqlite3.connect('moderasyon.db')
        self.cursor = self.db.cursor()
        self._setup_database()

    def _load_config(self):
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        return {}

    def _save_config(self):
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)

    def _setup_database(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS infractions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                moderator_id INTEGER NOT NULL,
                infraction_type TEXT NOT NULL,
                reason TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                duration_seconds INTEGER
            )
        ''')
        self.db.commit()
    
    def _add_infraction(self, guild_id, user_id, mod_id, inf_type, reason, duration=None):
        self.cursor.execute('''
            INSERT INTO infractions (guild_id, user_id, moderator_id, infraction_type, reason, duration_seconds)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (guild_id, user_id, mod_id, inf_type, reason, duration))
        self.db.commit()

   
    @app_commands.command(name="moderasyon-log-ayarla", description="Moderasyon kayıtlarının gönderileceği kanalı ayarlar.")
    @app_commands.default_permissions(manage_guild=True)
    async def mod_log_ayarla(self, interaction: discord.Interaction, kanal: discord.TextChannel):
        guild_id = str(interaction.guild.id)
        self.config[guild_id] = {'mod_log_channel_id': kanal.id}
        self._save_config()
        await interaction.response.send_message(f"Moderasyon log kanalı başarıyla {kanal.mention} olarak ayarlandı.", ephemeral=True)


  
    @app_commands.command(name="uyar", description="Bir üyeye uyarı verir.")
    @app_commands.default_permissions(manage_messages=True)
    async def uyar(self, interaction: discord.Interaction, üye: discord.Member, *, sebep: str):
        if üye.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner_id:
            return await interaction.response.send_message("Kendinizle aynı veya daha yüksek roldeki birini uyaramazsınız.", ephemeral=True)
        
        self._add_infraction(interaction.guild.id, üye.id, interaction.user.id, 'uyarı', sebep)
        
        try:
            await üye.send(f"**{interaction.guild.name}** sunucusunda bir uyarı aldınız. **Sebep:** {sebep}")
        except discord.Forbidden:
            pass 

        await interaction.response.send_message(f"{üye.mention} başarıyla uyarıldı. Sebep: {sebep}", ephemeral=True)

    @app_commands.command(name="sustur", description="Bir üyeyi belirtilen süreyle susturur.")
    @app_commands.default_permissions(moderate_members=True)
    async def sustur(self, interaction: discord.Interaction, üye: discord.Member, süre: str, *, sebep: str):
        if üye.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner_id:
            return await interaction.response.send_message("Kendinizle aynı veya daha yüksek roldeki birini susturamazsınız.", ephemeral=True)

        duration = parse_duration(süre)
        if not duration or duration.total_seconds() > 2419200: 
            return await interaction.response.send_message("Geçersiz süre formatı! Örnek: `10m`, `1h30m`, `7d`. (Maksimum 28 gün)", ephemeral=True)

        await üye.timeout(duration, reason=sebep)
        self._add_infraction(interaction.guild.id, üye.id, interaction.user.id, 'susturma', sebep, duration.total_seconds())

        try:
            await üye.send(f"**{interaction.guild.name}** sunucusunda `{süre}` süreyle susturuldunuz. **Sebep:** {sebep}")
        except discord.Forbidden:
            pass

        await interaction.response.send_message(f"{üye.mention}, `{süre}` süreyle başarıyla susturuldu. Sebep: {sebep}", ephemeral=True)

    @app_commands.command(name="ban", description="Bir üyeyi sunucudan yasaklar.")
    @app_commands.default_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, üye: discord.Member, *, sebep: str):
        if üye.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner_id:
            return await interaction.response.send_message("Kendinizle aynı veya daha yüksek roldeki birini yasaklayamazsınız.", ephemeral=True)

        self._add_infraction(interaction.guild.id, üye.id, interaction.user.id, 'ban', sebep)
        
        try:
            await üye.send(f"**{interaction.guild.name}** sunucusundan yasaklandınız. **Sebep:** {sebep}")
        except discord.Forbidden:
            pass
        
        await üye.ban(reason=sebep)
        await interaction.response.send_message(f"{üye.mention} başarıyla sunucudan yasaklandı. Sebep: {sebep}", ephemeral=True)


  
    @app_commands.command(name="cv", description="Bir üyenin ceza geçmişini gösterir.")
    @app_commands.default_permissions(manage_messages=True)
    async def cv(self, interaction: discord.Interaction, üye: discord.Member):
        guild_id = str(interaction.guild.id)
        if guild_id not in self.config or 'mod_log_channel_id' not in self.config[guild_id]:
            return await interaction.response.send_message("Moderasyon log kanalı ayarlanmamış. Lütfen önce `/moderasyon-log-ayarla` komutunu kullanın.", ephemeral=True)

        log_channel = self.bot.get_channel(self.config[guild_id]['mod_log_channel_id'])
        if not log_channel:
            return await interaction.response.send_message("Ayarlanan log kanalı bulunamadı. Lütfen tekrar ayarlayın.", ephemeral=True)
        
        self.cursor.execute("SELECT infraction_type, COUNT(*) FROM infractions WHERE guild_id = ? AND user_id = ? GROUP BY infraction_type",
                            (interaction.guild.id, üye.id))
        counts = dict(self.cursor.fetchall())
        
        uyarı_sayısı = counts.get('uyarı', 0)
        susturma_sayısı = counts.get('susturma', 0)
        ban_sayısı = counts.get('ban', 0)

        self.cursor.execute("SELECT moderator_id, infraction_type, reason, timestamp FROM infractions WHERE guild_id = ? AND user_id = ? ORDER BY timestamp DESC LIMIT 5",
                            (interaction.guild.id, üye.id))
        recent_infractions = self.cursor.fetchall()

        embed = discord.Embed(
            title=f"{üye.display_name} Ceza Dökümü",
            color=discord.Color.orange(),
            timestamp=datetime.datetime.now()
        )
        embed.set_thumbnail(url=üye.display_avatar.url)
        embed.add_field(name="Ceza Sayıları", 
                        value=f"**Uyarı:** {uyarı_sayısı}\n"
                              f"**Susturma:** {susturma_sayısı}\n"
                              f"**Ban:** {ban_sayısı}", 
                        inline=False)

        if recent_infractions:
            desc = ""
            for mod_id, inf_type, reason, ts in recent_infractions:
                mod = interaction.guild.get_member(mod_id)
                mod_mention = mod.mention if mod else f"ID: {mod_id}"
                dt_object = datetime.datetime.strptime(ts, '%Y-%m-%d %H:%M:%S.%f' if '.' in ts else '%Y-%m-%d %H:%M:%S')
                ts_formatted = f"<t:{int(dt_object.timestamp())}:R>"
                desc += f"**{inf_type.title()}** - {ts_formatted} - Yetkili: {mod_mention}\n*Sebep: {reason}*\n"
            embed.add_field(name="Son 5 Ceza", value=desc, inline=False)
        
        try:
            await log_channel.send(embed=embed)
            await interaction.response.send_message(f"{üye.mention} kullanıcısının ceza dökümü {log_channel.mention} kanalına gönderildi.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message(f"Log kanalına ({log_channel.mention}) mesaj gönderme iznim yok.", ephemeral=True)

async def setup(bot: commands.Bot):
    await bot.add_cog(ModerasyonSistemi(bot))