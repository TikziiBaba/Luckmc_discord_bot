import discord
from discord.ext import commands
from discord import app_commands
import datetime
import sqlite3
import json

class Anket(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.REACTION_EMOJIS = ["🇦", "🇧", "🇨", "🇩", "🇪", "🇫", "🇬", "🇭", "🇮", "🇯"]
        self.OPTION_MARKERS = ["A:", "B:", "C:", "D:", "E:", "F:", "G:", "H:", "I:", "J:"]
        
        
        self.db = sqlite3.connect("luckmc_bot.db")
        self.cursor = self.db.cursor()
        self._setup_database()

        print("Anket Cog'u (Veritabanı Destekli) yüklendi.")

    def _setup_database(self):
        """Anket bilgilerini saklamak için tablo oluşturur."""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS polls (
                message_id INTEGER PRIMARY KEY,
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                author_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                options TEXT NOT NULL,
                is_active BOOLEAN DEFAULT TRUE
            )
        ''')
        self.db.commit()

    def cog_unload(self):
        """Cog kapatıldığında veritabanı bağlantısını kapatır."""
        self.db.close()

    @app_commands.command(name="anket", description="Yeni, tek oylamalı bir anket başlatır.")
    @app_commands.describe(
        soru="Anketin sorusu ne olacak?",
        secenek_1="İlk seçenek (zorunlu).",
        secenek_2="İkinci seçenek (zorunlu).",
        secenek_10="Onuncu seçenek (isteğe bağlı).",
        resim_url="Ankete eklenecek resmin URL'si (isteğe bağlı)."
    )
    async def anket(self, interaction: discord.Interaction, soru: str, secenek_1: str, secenek_2: str,
                    secenek_3: str = None, secenek_4: str = None, secenek_5: str = None,
                    secenek_6: str = None, secenek_7: str = None, secenek_8: str = None,
                    secenek_9: str = None, secenek_10: str = None, resim_url: str = None):
        
        secenekler = [s for s in [secenek_1, secenek_2, secenek_3, secenek_4, secenek_5,
                                  secenek_6, secenek_7, secenek_8, secenek_9, secenek_10] if s is not None]

        if len(secenekler) < 2:
            return await interaction.response.send_message("Bir anket oluşturmak için en az 2 seçenek belirtmelisiniz.", ephemeral=True)

        secenek_metni = ""
        for i, secenek in enumerate(secenekler):
            secenek_metni += f"**{self.OPTION_MARKERS[i]}** {secenek}\n\n"

        embed = discord.Embed(title=f"📊 {soru}", description=secenek_metni, color=discord.Color.green(), timestamp=interaction.created_at)
        embed.set_footer(text=f"Oluşturan: {interaction.user.display_name}", icon_url=interaction.user.display_avatar.url)
        if resim_url:
            embed.set_image(url=resim_url)

        await interaction.response.defer()
        anket_mesaji = await interaction.followup.send(embed=embed)

        for i in range(len(secenekler)):
            await anket_mesaji.add_reaction(self.REACTION_EMOJIS[i])

        
        self.cursor.execute(
            "INSERT INTO polls (message_id, guild_id, channel_id, author_id, question, options, is_active) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (anket_mesaji.id, interaction.guild.id, interaction.channel.id, interaction.user.id, soru, json.dumps(secenekler), True)
        )
        self.db.commit()

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        """Bir mesaja reaksiyon eklendiğinde tek oy kuralını uygular."""
        if not payload.guild_id or payload.member.bot:
            return

       
        self.cursor.execute("SELECT options FROM polls WHERE message_id = ? AND is_active = ?", (payload.message_id, True))
        result = self.cursor.fetchone()
        if not result:
            return

       
        secenekler_sayisi = len(json.loads(result[0]))
        gecerli_emojiler = self.REACTION_EMOJIS[:secenekler_sayisi]
        
        if str(payload.emoji) not in gecerli_emojiler:
            return 

      
        try:
            channel = self.bot.get_channel(payload.channel_id)
            message = await channel.fetch_message(payload.message_id)
        except (discord.NotFound, discord.Forbidden):
            return

        for reaction in message.reactions:
            
            if str(reaction.emoji) != str(payload.emoji):
                try:
                   
                    await reaction.remove(payload.member)
                except discord.Forbidden:
                   
                    pass
        print(f"{payload.member.name} anket oyu verdi, diğer oyları kontrol edildi.")


    @app_commands.command(name="anket-bitir", description="Belirtilen anketi sonlandırır ve sonuçları gösterir.")
    @app_commands.describe(mesaj_id="Sonlandırılacak anketin mesaj ID'si.")
    async def anket_bitir(self, interaction: discord.Interaction, mesaj_id: str):
        if not mesaj_id.isdigit():
            return await interaction.response.send_message("Lütfen geçerli bir mesaj ID'si girin.", ephemeral=True)
        
        
        self.cursor.execute("SELECT message_id FROM polls WHERE message_id = ?", (int(mesaj_id),))
        if not self.cursor.fetchone():
             return await interaction.response.send_message("Bu mesaj ID'si bir ankete ait değil.", ephemeral=True)
        
        try:
            anket_mesaji = await interaction.channel.fetch_message(int(mesaj_id))
        except discord.NotFound:
            return await interaction.response.send_message("Bu kanalda belirtilen ID'ye sahip bir mesaj bulunamadı.", ephemeral=True)
        
        if anket_mesaji.author != self.bot.user or not anket_mesaji.embeds:
            return await interaction.response.send_message("Bu komut sadece bot tarafından oluşturulan anketler için kullanılabilir.", ephemeral=True)

        orijinal_embed = anket_mesaji.embeds[0]
        if orijinal_embed.title.startswith("[SONUÇLANDI]"):
            return await interaction.response.send_message("Bu anket zaten sonuçlandırılmış.", ephemeral=True)

        
        desc_lines = orijinal_embed.description.split('\n\n')
        option_texts = [' '.join(line.split(' ')[1:]) for line in desc_lines if line]
        results = []; toplam_oy = 0
        for reaction in anket_mesaji.reactions:
            if str(reaction.emoji) in self.REACTION_EMOJIS:
                oy_sayisi = reaction.count - 1; toplam_oy += oy_sayisi
                emoji_index = self.REACTION_EMOJIS.index(str(reaction.emoji))
                secenek_metni = option_texts[emoji_index]
                results.append((secenek_metni, oy_sayisi))
        results.sort(key=lambda x: x[1], reverse=True)
        if toplam_oy == 0: kazanan_metni = "Kimse oy kullanmadı!"
        else:
            max_votes = results[0][1]
            winners = [res for res in results if res[1] == max_votes]
            kazanan_metni = " & ".join([f"**{w[0].strip()}** ({w[1]} oy)" for w in winners])
        
        orijinal_embed.title = f"[SONUÇLANDI] {orijinal_embed.title.lstrip('📊 ')}"
        orijinal_embed.color = discord.Color.red()
        orijinal_embed.clear_fields()
        orijinal_embed.add_field(name="🏆 Kazanan", value=kazanan_metni, inline=False)
        orijinal_embed.set_footer(text=f"Toplam {toplam_oy} oy kullanıldı.")
        
        await anket_mesaji.edit(embed=orijinal_embed)
        await anket_mesaji.clear_reactions()

        
        self.cursor.execute("UPDATE polls SET is_active = ? WHERE message_id = ?", (False, anket_mesaji.id))
        self.db.commit()

        await interaction.response.send_message(f"`{mesaj_id}` ID'li anket başarıyla sonlandırıldı!", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Anket(bot))