import discord
from discord.ext import commands
from discord import app_commands, Role, TextChannel, Member

from utils.config_manager import load_staff_config, save_staff_config, generate_random_code

class StaffCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="setupyetkili", description="Yetkili alım sistemi için rol, log kanalı ve davet linkini ayarlar.")
    @app_commands.describe(
        yetkili_rolu="`/yetkilial` komutunu kullanabilecek rol.",
        log_kanali_yetkili="Üretilen yetkili kodlarının gönderileceği metin kanalı.",
        davet_linki="Seçilen oyuncuya DM ile gönderilecek Discord sunucu davet linki."
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def setupyetkili(self, interaction: discord.Interaction, yetkili_rolu: Role, log_kanali_yetkili: TextChannel, davet_linki: str):
        await interaction.response.defer(ephemeral=True)
        config = load_staff_config()
        guild_id_str = str(interaction.guild.id)

        config[guild_id_str] = {
            "yetkili_rol_id": yetkili_rolu.id,
            "log_kanal_id": log_kanali_yetkili.id,
            "davet_linki": davet_linki
        }
        save_staff_config(config)

        await interaction.followup.send(
            f"✅ **Yetkili alım sistemi ayarlandı!**\n"
            f"**Komutu kullanabilecek rol:** {yetkili_rolu.mention}\n"
            f"**Yetkili Kod Log kanalı:** {log_kanali_yetkili.mention}\n"
            f"**Oyuncuya gönderilecek Davet Linki:** <{davet_linki}>",
            ephemeral=True
        )

    @app_commands.command(name="yetkilial", description="Seçilen oyuncuya özel bir yetkili kodu üretir, DM gönderir ve loglar.")
    @app_commands.describe(oyuncu="Kod üretilecek ve DM gönderilecek oyuncu/üye.")
    async def yetkilial(self, interaction: discord.Interaction, oyuncu: Member):
        await interaction.response.defer(ephemeral=True)
        config = load_staff_config()
        guild_id_str = str(interaction.guild.id)

        if guild_id_str not in config:
            await interaction.followup.send("❌ Yetkili alım sistemi bu sunucuda ayarlanmamış. `/setupyetkili` kullanın.", ephemeral=True)
            return

        guild_config = config[guild_id_str]
        yetkili_rol_id = guild_config.get("yetkili_rol_id")
        log_kanal_id = guild_config.get("log_kanal_id")
        davet_linki = guild_config.get("davet_linki")

        
        yetkili_rol = interaction.guild.get_role(yetkili_rol_id)
        
        if not interaction.user.guild_permissions.administrator and (not yetkili_rol or yetkili_rol not in interaction.user.roles):
            await interaction.followup.send(f"❌ Bu komutu kullanmak için gerekli olan {yetkili_rol.mention} rolüne veya yönetici iznine sahip değilsiniz.", ephemeral=True)
            return

        log_kanali_yetkili = interaction.guild.get_channel(log_kanal_id)
        if not isinstance(log_kanali_yetkili, TextChannel):
            await interaction.followup.send(f"❌ Ayarlanan yetkili log kanalı bulunamadı veya artık bir metin kanalı değil.", ephemeral=True)
            return

        uretilen_kod = generate_random_code()
        dm_gonderildi_mi = False

        
        try:
            dm_embed = discord.Embed(
                title=f"🎉 {interaction.guild.name} Yetkili Ekibine Davetlisiniz!",
                description=f"Merhaba {oyuncu.display_name},\nSizi ekibimize davet etmekten mutluluk duyarız!",
                color=discord.Color.green()
            )
            dm_embed.add_field(name="🔑 Size Özel Kodunuz", value=f"`{uretilen_kod}`", inline=False)
            if interaction.guild.icon:
                dm_embed.set_thumbnail(url=interaction.guild.icon.url)
            dm_embed.set_footer(text="LuckMC.net | Kurallara uymak herkesin sorumluluğundadır.")
            await oyuncu.send(embed=dm_embed)
            await oyuncu.send(f"**Davet Linki Geçersiz Olarak Gözüküyor İse Manuel Olarak Katılın**")
            await oyuncu.send(f"🔗 Akademi Linki: {davet_linki}")
            dm_gonderildi_mi = True
        except discord.Forbidden:
            print(f"Oyuncuya DM gönderilemedi (ID: {oyuncu.id}), muhtemelen DM'leri kapalı.")
        except Exception as e:
            print(f"Oyuncuya DM gönderirken bilinmeyen bir hata oluştu: {e}")

       
        log_embed = discord.Embed(
            title="🔒 Yeni Yetkili Kodu Ataması",
            description=f"**Oyuncu:** {oyuncu.mention} (`{oyuncu.id}`)\n**Kod:** `{uretilen_kod}`",
            color=discord.Color.green()
        )
        log_embed.add_field(name="İşlemi Yapan Yetkili", value=interaction.user.mention, inline=False)
        dm_status = "✅ Başarıyla gönderildi." if dm_gonderildi_mi else "⚠️ Gönderilemedi (Kullanıcının DM'leri kapalı olabilir)."
        log_embed.add_field(name="DM Durumu", value=dm_status, inline=False)
        log_embed.set_footer(text="LuckMC.net | Kurallara uymak herkesin sorumluluğundadır.")
        log_embed.timestamp = discord.utils.utcnow()
        if oyuncu.display_avatar:
            log_embed.set_thumbnail(url=oyuncu.display_avatar.url)
        
        await log_kanali_yetkili.send(embed=log_embed)

        
        if dm_gonderildi_mi:
            await interaction.followup.send(f"✅ Kod üretildi, {oyuncu.mention} adlı kullanıcıya DM ile gönderildi ve işlem loglandı.", ephemeral=True)
        else:
            await interaction.followup.send(f"✅ Kod üretildi ve loglandı. ⚠️ Ancak, oyuncuya DM gönderilemedi.", ephemeral=True)

async def setup(bot: commands.Bot):
    """Cog'u bota ekleyen ana fonksiyon."""
    await bot.add_cog(StaffCog(bot))