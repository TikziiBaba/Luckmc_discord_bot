import discord
from discord.ext import commands
from discord import app_commands, ui, ButtonStyle, Role, TextChannel, TextStyle
import datetime
import io

from utils.config_manager import load_complaint_config, save_complaint_config


class ComplaintResultModal(ui.Modal, title="Şikayet Sonucu ve Açıklama"):
    result_text = ui.TextInput(
        label="Uygulanan İşlem ve Açıklama",
        style=TextStyle.paragraph,
        placeholder="Örn: Kullanıcıya 3 gün susturma cezası uygulandı. Kanıtlar yeterli görüldü.",
        required=True,
        max_length=1000
    )

    def __init__(self, main_embed: discord.Embed):
        super().__init__()
        self.main_embed = main_embed

    async def on_submit(self, interaction: discord.Interaction):
        final_embed = self.main_embed.copy()
        final_embed.title = "✅ Şikayet Sonuçlandı"
        final_embed.color = discord.Color.dark_green()
        
        final_embed.add_field(name="İşlemi Yapan Yetkili", value=f"{interaction.user.mention} (`{interaction.user.id}`)", inline=True)
        final_embed.add_field(name="Sonuç ve Açıklama", value=f"```{self.result_text.value}```", inline=False)
        
       
        await interaction.message.edit(embed=final_embed, view=None, attachments=interaction.message.attachments)
        
        try:
            user_field = next((f for f in self.main_embed.fields if f.name == "Şikayet Eden"), None)
            if not user_field: raise ValueError("Şikayet Eden alanı bulunamadı.")
            user_id = int(user_field.value.split('`')[1])
            user = await interaction.client.fetch_user(user_id)
            
            if user:
                dm_embed = discord.Embed(
                    title="Şikayetiniz Hakkında Bir Güncelleme Var",
                    description=f"Merhaba, **{interaction.guild.name}** sunucusundaki şikayetiniz bir yetkili tarafından sonuçlandırıldı.",
                    color=discord.Color.green()
                )
                dm_embed.add_field(name="Yetkilinin Açıklaması", value=self.result_text.value)
                dm_embed.set_footer(text="İlginiz için teşekkür ederiz.")
                await user.send(embed=dm_embed)
        except Exception as e:
            print(f"Şikayetçiye DM gönderilirken hata oluştu: {e}")
            await interaction.response.send_message("Oyuncuya DM gönderilemedi ancak şikayet sonuçlandırıldı.", ephemeral=True)
            return

        await interaction.response.send_message("Şikayet başarıyla sonuçlandırıldı ve oyuncuya bilgi verildi.", ephemeral=True)


class ComplaintActionView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="İşlem Uygula", style=ButtonStyle.primary, emoji="✅", custom_id="process_complaint_button_v3")
    async def process_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ Bu butonu kullanmak için 'Mesajları Yönet' yetkisine sahip olmalısınız.", ephemeral=True)
            return

        main_embed = interaction.message.embeds[0]
        
        if "İşlemi Yapan Yetkili" in str(main_embed.fields):
             await interaction.response.send_message("Bu şikayet zaten başka bir yetkili tarafından işleme alınmış veya sonuçlandırılmış.", ephemeral=True)
             return

        modal = ComplaintResultModal(main_embed)
        await interaction.response.send_modal(modal)


class ComplaintCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.complaint_cooldowns = {}
        self.cooldown_seconds = 240

    @app_commands.command(name="setupşikayet", description="Otomatik şikayet sistemini kurar.")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_complaint(self, interaction: discord.Interaction, şikayet_kanalı: TextChannel, log_kanalı: TextChannel, yetkili_rolü: Role):
        await interaction.response.defer(ephemeral=True)
        config = load_complaint_config()
        guild_id_str = str(interaction.guild.id)
        config[guild_id_str] = {"complaint_channel_id": şikayet_kanalı.id, "log_channel_id": log_kanalı.id, "staff_role_id": yetkili_rolü.id}
        save_complaint_config(config)
        new_description = (
            "# Merhaba Oyuncu :wave:\n\n"
            "Sizlere değer veriyoruz. Bu kanal üzerinden oyun içerisinden veya Discord üzerinden yapılan, <#1402767254059483226> dışında rahatsız edici bir harekette bulunan oyuncuyu şikayetinizi belirterek bizlere iletebilirsiniz.\n\n"
            "Yetkili ekibimiz sizlere her zaman yardım etmek için hazır durumdadır.\n\n"
            "**Peki ya siz:bangbang:**\n"
            "Asla bir oyuncuya iftira atmaya kalkışmayın. **Luckmc** sunucusunda herkes eşittir ve oyuncuların haklarını daima önemseriz.\n\n"
            "Yaptığınız şikayetin türüne göre işlem başlatılır, detaylı şekilde incelenir ve yetkili kişi karar verir.\n\n"
            "Lütfen şikayetlerinizi oluştururken olabildiğince **detaylı** ve **kanıtlı** (ekran görüntüsü ile) olmasına özen gösterin. Bu, işlemlerin hızlanmasını ve doğru bir şekilde sonuçlanmasını sağlar.\n\n"
            "**www.Luckmc.net - oyna.luckmc.net**"
        )
        info_embed = discord.Embed(title="Şikayet Kanalı Bilgilendirmesi", description=new_description, color=discord.Color.green())
        try:
            await şikayet_kanalı.purge(limit=100)
            await şikayet_kanalı.send(embed=info_embed)
        except discord.Forbidden:
            await interaction.followup.send(f"⚠️ Ayarlar kaydedildi, ancak botun {şikayet_kanalı.mention} kanalına mesaj gönderme/silme yetkisi yok.", ephemeral=True)
            return
        await interaction.followup.send(f"✅ Şikayet sistemi başarıyla ayarlandı!", ephemeral=True)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not message.guild: return
        config = load_complaint_config()
        guild_id_str = str(message.guild.id)
        guild_config = config.get(guild_id_str)

        if guild_config and message.channel.id == guild_config.get("complaint_channel_id"):
            if message.author.bot and message.author.id != self.bot.user.id:
                try: await message.delete()
                except (discord.Forbidden, discord.NotFound): pass
                return
            
            if message.author.id == self.bot.user.id: return
            
            now = datetime.datetime.now(datetime.timezone.utc)
            user_id = message.author.id
            if user_id in self.complaint_cooldowns:
                time_since = now - self.complaint_cooldowns[user_id]
                if time_since.total_seconds() < self.cooldown_seconds:
                    remaining_seconds = int(self.cooldown_seconds - time_since.total_seconds())
                    try: await message.author.send(f"❌ Çok hızlı şikayet gönderiyorsun! Lütfen **{remaining_seconds} saniye** sonra tekrar dene.")
                    except discord.Forbidden: pass
                    await message.delete(); return
            self.complaint_cooldowns[user_id] = now
            
            log_channel = self.bot.get_channel(guild_config.get("log_channel_id"))
            staff_role = message.guild.get_role(guild_config.get("staff_role_id"))
            if not log_channel: return
            
            text_content = message.content if message.content else "*Yazılı metin bulunmuyor.*"
            embed = discord.Embed(title="🚨 Yeni Şikayet Geldi", description=f"```{text_content}```", color=discord.Color.red(), timestamp=discord.utils.utcnow())
            embed.set_author(name=f"{message.author.display_name} Tarafından", icon_url=message.author.display_avatar.url)
            embed.add_field(name="Şikayet Eden", value=f"{message.author.mention}\n`{message.author.id}`", inline=True)
            embed.add_field(name="Kanal", value=message.channel.mention, inline=True)
            
            image_file = None
            if message.attachments:
                attachment_links = "\n".join([f"[{att.filename}]({att.url})" for att in message.attachments])
                embed.add_field(name="📎 Kanıt(lar)", value=attachment_links, inline=False)
                for attachment in message.attachments:
                    if attachment.content_type and attachment.content_type.startswith("image/"):
                        image_data = await attachment.read()
                        image_file = discord.File(io.BytesIO(image_data), filename=attachment.filename)
                        embed.set_image(url=f"attachment://{attachment.filename}")
                        break
            
            embed.set_footer(text=f"Şikayet Kanalı: #{message.channel.name}")
            ping_content = staff_role.mention if staff_role else "*Yetkili rolü bulunamadı.*"

            try:
                if image_file:
                    await log_channel.send(content=ping_content, embed=embed, file=image_file, view=ComplaintActionView())
                else:
                    await log_channel.send(content=ping_content, embed=embed, view=ComplaintActionView())
            except discord.Forbidden:
                print(f"Hata: {log_channel.name} kanalına mesaj gönderme iznim yok.")
            
            try:
                await message.author.send(f"Merhaba! **{message.guild.name}** sunucusundaki şikayetiniz başarıyla yetkililere iletildi.")
            except discord.Forbidden: pass
            try:
                await message.delete()
            except (discord.Forbidden, discord.NotFound): pass

async def setup(bot: commands.Bot):
    bot.add_view(ComplaintActionView())
    await bot.add_cog(ComplaintCog(bot))