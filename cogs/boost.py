import discord
from discord.ext import commands, tasks
from discord import app_commands, TextChannel
import datetime
import sqlite3
import os

class TakviyeciCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = sqlite3.connect('moderasyon.db') 
        self.cursor = self.db.cursor()
        self._setup_database()
        self.update_booster_panel_task.start()

    def _setup_database(self):
        """Otomatik güncellenecek mesajların bilgilerini saklamak için tablo oluşturur."""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS auto_update_panels (
                guild_id INTEGER PRIMARY KEY,
                channel_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                panel_type TEXT NOT NULL
            )
        ''')
        self.db.commit()

    
    def cog_unload(self):
        self.update_booster_panel_task.cancel()

    async def _create_booster_embed(self, guild: discord.Guild) -> discord.Embed:
        """Takviyeci listesi embed'ini oluşturan yardımcı fonksiyon."""
        boosters = guild.premium_subscribers

        embed = discord.Embed(
            title="💖 Sunucu Takviyesi Bilgileri",
            color=discord.Color.green(),
            timestamp=datetime.datetime.now()
        )
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        ayricaliklar = (
            "**1.** 💎 Özel `Booster` rolü ve ikonu.\n"
            "**2.** 🎁 Sunucuda özel ödüller.\n"
            "**3.** 🐱 Tatlı kediler ile vakit geçirebilmek."
        )
        embed.add_field(name="💎 Sunucu Takviyesi Ayrıcalıkları", value=ayricaliklar, inline=False)
        
        if not boosters:
            embed.description = "Şu anda sunucumuza takviye yapan kimse bulunmuyor.\nYukarıdaki ayrıcalıklara sahip olmak için ilk takviyeci sen olabilirsin!"
            return embed

        now = datetime.datetime.now(datetime.timezone.utc)
        new_boosters = []
        veteran_boosters = []

        for member in boosters:
            days_boosted = (now - member.premium_since).days
            if days_boosted < 30:
                new_boosters.append(member)
            else:
                veteran_boosters.append(member)
        
        new_boosters.sort(key=lambda m: m.premium_since)
        veteran_boosters.sort(key=lambda m: m.premium_since)

        if new_boosters:
            new_lines = [f"**{i}.** {m.mention} (`{(now - m.premium_since).days}` gündür takviye basıyor)" for i, m in enumerate(new_boosters, 1)]
            embed.add_field(name="🚀 Yeni Takviyecilerimiz", value="\n".join(new_lines), inline=False)

        if veteran_boosters:
            vet_lines = [f"**{i}.** {m.mention} (`{round((now - m.premium_since).days / 30.44)}` aydır takviye basıyor)" for i, m in enumerate(veteran_boosters, 1)]
            embed.add_field(name="👑 Eski Takviyecilerimiz", value="\n".join(vet_lines), inline=False)
            
        embed.set_footer(text="Sunucumuza destek olduğunuz için teşekkür ederiz! ")
        return embed

    @app_commands.command(name="takviyeciler-panel-kur", description="Otomatik güncellenen takviyeci paneli kurar.")
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(kanal="Panelin gönderileceği metin kanalı.")
    async def setup_booster_panel(self, interaction: discord.Interaction, kanal: TextChannel):
        await interaction.response.defer(ephemeral=True)

       
        self.cursor.execute("SELECT channel_id, message_id FROM auto_update_panels WHERE guild_id = ?", (interaction.guild.id,))
        result = self.cursor.fetchone()
        if result:
            try:
                old_channel = self.bot.get_channel(result[0])
                if old_channel:
                    old_message = await old_channel.fetch_message(result[1])
                    await old_message.delete()
            except (discord.NotFound, discord.Forbidden):
                pass 
        
        
        initial_embed = await self._create_booster_embed(interaction.guild)
        try:
            panel_message = await kanal.send(embed=initial_embed)
        except discord.Forbidden:
            await interaction.followup.send("❌ Belirtilen kanala mesaj gönderme iznim yok.", ephemeral=True)
            return

        
        self.cursor.execute(
            "INSERT OR REPLACE INTO auto_update_panels (guild_id, channel_id, message_id, panel_type) VALUES (?, ?, ?, ?)",
            (interaction.guild.id, kanal.id, panel_message.id, 'booster_list')
        )
        self.db.commit()

        await interaction.followup.send(f"✅ Otomatik takviyeci paneli başarıyla {kanal.mention} kanalına kuruldu. Her 6 saatte bir güncellenecektir.", ephemeral=True)


    @tasks.loop(hours=6)
    async def update_booster_panel_task(self):
        """Arka planda çalışarak tüm sunuculardaki takviyeci panellerini günceller."""
        self.cursor.execute("SELECT guild_id, channel_id, message_id FROM auto_update_panels WHERE panel_type = 'booster_list'")
        all_panels = self.cursor.fetchall()

        for guild_id, channel_id, message_id in all_panels:
            try:
                guild = self.bot.get_guild(guild_id)
                if not guild: continue

                channel = guild.get_channel(channel_id)
                if not channel: continue

                message = await channel.fetch_message(message_id)
                
                
                new_embed = await self._create_booster_embed(guild)
                await message.edit(embed=new_embed)
                print(f"'{guild.name}' sunucusundaki takviyeci paneli güncellendi.")

            except discord.NotFound:
                
                self.cursor.execute("DELETE FROM auto_update_panels WHERE message_id = ?", (message_id,))
                self.db.commit()
                print(f"ID'si {message_id} olan panel mesajı bulunamadı, veritabanından silindi.")
            except Exception as e:
                print(f"Takviyeci paneli güncellenirken bir hata oluştu: {e}")

    @update_booster_panel_task.before_loop
    async def before_update_task(self):
        """Döngünün başlamadan önce botun hazır olmasını bekler."""
        await self.bot.wait_until_ready()


async def setup(bot: commands.Bot):
    await bot.add_cog(TakviyeciCog(bot))