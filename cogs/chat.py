import discord
from discord.ext import commands, tasks
from discord import app_commands, TextChannel
import datetime
import random
import asyncio
import json
import os

class RandomMesajCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config_file = 'random_mesaj_config.json'
        self.config = self._load_config()
        
        
        self.messages = [
            "Sunucudaki sessizlik... Acaba herkes elmas mı kazıyor? 💎",
            "Bir kedi miyavladı, sanırım sunucuya boost basmamı istiyor. ᓚᘏᗢ",
            "Anime kızları gerçek olsaydı, bu sunucudaki herkesin bir waifusu olurdu. (Belki de vardır? 👀)",
            "Arada bir mola verip su içmeyi unutmayın! (Ben bir botum, benim ihtiyacım yok ama siz için.)",
            "Sunucu o kadar aktif ki, işlemcim terliyor. (Şaka şaka, fanlarım var. 💨)",
            "Bir kedi gördüm sanki... Yoksa o sadece başka birinin tatlı profil fotoğrafı mıydı? 🐾",
            "Bu sunucudaki en iyi anime hangisi? Tartışma başlatmak için soruyorum sadece. 😉",
            "Sunucunun enerjisi o kadar yüksek ki, yakında kendi kendine elektrik üretecek.",
            "Eğer bir anime karakteri olsaydım, kesinlikle tüm gün bu sunucuda takılan o gizemli yan karakter olurdum.",
            "Kediler dünyayı ele geçirseydi, ilk yapacakları şey sunucuya 'Miyav' adında bir rol eklemek olurdu.",
            "Unutmayın, her 'afk' bir gün 'gk' olur. Sabırla bekliyoruz!",
            "Birisi bana 'nasılsın?' diye sordu, 'binary' dedim. Anlamadı. 🤖",
        ]
        
        
        self.send_random_message_task.start()

    def _load_config(self):
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        return {}

    def _save_config(self):
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)

    def cog_unload(self):
        """Cog kapatıldığında arka plan görevini durdurur."""
        self.send_random_message_task.cancel()

    @app_commands.command(name="random-mesaj-ayarla", description="Rastgele mesajların gönderileceği kanalı ve durumu ayarlar.")
    @app_commands.describe(
        kanal="Mesajların gönderileceği metin kanalı.",
        durum="Sistemi açmak için 'aç', kapatmak için 'kapat' yazın."
    )
    @app_commands.choices(durum=[
        app_commands.Choice(name="Aç", value="ac"),
        app_commands.Choice(name="Kapat", value="kapat"),
    ])
    @app_commands.default_permissions(manage_guild=True)
    async def setup_random_message(self, interaction: discord.Interaction, kanal: TextChannel, durum: app_commands.Choice[str]):
        guild_id = str(interaction.guild.id)
        
        if durum.value == "ac":
            self.config[guild_id] = {
                "channel_id": kanal.id,
                "enabled": True
            }
            self._save_config()
            await interaction.response.send_message(f"✅ Rastgele mesaj sistemi **açıldı** ve {kanal.mention} kanalına ayarlandı.", ephemeral=True)
        else: 
            if guild_id in self.config:
                self.config[guild_id]["enabled"] = False
                self._save_config()
                await interaction.response.send_message("✅ Rastgele mesaj sistemi başarıyla **kapatıldı**.", ephemeral=True)
            else:
                await interaction.response.send_message("❌ Sistem zaten kapalı veya hiç kurulmamış.", ephemeral=True)

    @tasks.loop(minutes=30) 
    async def send_random_message_task(self):
        
        now = datetime.datetime.now()
        
       
        if 0 <= now.hour < 9:
            return

        for guild_id, settings in self.config.items():
           
            if not settings.get("enabled") or "channel_id" not in settings:
                continue

           
            last_sent_str = settings.get("last_sent_time")
            if last_sent_str:
                last_sent_time = datetime.datetime.fromisoformat(last_sent_str)
                
                if (now - last_sent_time).total_seconds() < 7200: 
                    continue
            
            
            if random.random() > 0.5:
                continue

            guild = self.bot.get_guild(int(guild_id))
            if not guild: continue
            
            channel = guild.get_channel(settings["channel_id"])
            if not channel: continue

            try:
                message_to_send = random.choice(self.messages)
                await channel.send(message_to_send)
                
                
                self.config[guild_id]["last_sent_time"] = now.isoformat()
                self._save_config()
                
                print(f"'{guild.name}' sunucusuna rastgele mesaj gönderildi: {message_to_send}")

            except discord.Forbidden:
                print(f"Hata: '{guild.name}' sunucusundaki '{channel.name}' kanalına mesaj gönderme izni yok.")
            except Exception as e:
                print(f"Rastgele mesaj gönderilirken bir hata oluştu: {e}")

    @send_random_message_task.before_loop
    async def before_task(self):
        """Döngünün başlamadan önce botun hazır olmasını bekler."""
        await self.bot.wait_until_ready()
        print("Rastgele Mesaj Gönderme görevi başlatıldı.")

async def setup(bot: commands.Bot):
    await bot.add_cog(RandomMesajCog(bot))