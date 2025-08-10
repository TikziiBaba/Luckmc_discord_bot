import discord
from discord.ext import commands
from discord import app_commands
import datetime

class BilgiKomutlariCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="sunucu-bilgi", description="Sunucu hakkında detaylı bilgi verir.")
    async def sunucu_bilgi(self, interaction: discord.Interaction):
        
        guild = interaction.guild

        
        insan_sayisi = sum(1 for member in guild.members if not member.bot)
        bot_sayisi = sum(1 for member in guild.members if member.bot)
        
        
        online_members = sum(1 for member in guild.members if member.status != discord.Status.offline)

        
        embed = discord.Embed(
            title=f"📊 {guild.name} Sunucu Bilgileri",
            description=f"İşte bu sunucunun tüm detayları!",
            color=discord.Color.blurple(),
            timestamp=datetime.datetime.now()
        )

        
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        
        if guild.banner:
            embed.set_image(url=guild.banner.url)

        

        
        embed.add_field(
            name="👑 Genel Bilgiler",
            value=f"**Sahip:** {guild.owner.mention}\n"
                  f"**Oluşturulma:** <t:{int(guild.created_at.timestamp())}:F>\n"
                  f"**Sunucu ID:** `{guild.id}`",
            inline=False
        )

       
        embed.add_field(
            name="👥 Üye İstatistikleri",
            value=f"**Toplam Üye:** {guild.member_count}\n"
                  f"**İnsanlar:** {insan_sayisi}\n"
                  f"**Botlar:** {bot_sayisi}\n"
                  f"**Aktif Üyeler:** {online_members}",
            inline=True
        )

       
        embed.add_field(
            name="📁 Kanal & Rol Bilgileri",
            value=f"**Metin Kanalları:** {len(guild.text_channels)}\n"
                  f"**Ses Kanalları:** {len(guild.voice_channels)}\n"
                  f"**Kategoriler:** {len(guild.categories)}\n"
                  f"**Roller:** {len(guild.roles)}",
            inline=True
        )
        
       
        embed.add_field(
            name="✨ Sunucu Takviyesi",
            value=f"**Seviye:** {guild.premium_tier}\n"
                  f"**Takviye Sayısı:** {guild.premium_subscription_count}",
            inline=True
        )
        
       
        animated_emojis = sum(1 for emoji in guild.emojis if emoji.animated)
        static_emojis = len(guild.emojis) - animated_emojis
        
        embed.add_field(
            name="🎨 Emoji & Sticker Bilgileri",
            value=f"**Toplam Emoji:** {len(guild.emojis)} / {guild.emoji_limit*2}\n"
                  f"  - **Statik:** {static_emojis}\n"
                  f"  - **Hareketli:** {animated_emojis}\n"
                  f"**Sticker Sayısı:** {len(guild.stickers)} / {guild.sticker_limit}",
            inline=True
        )
        
        

        embed.set_footer(text=f"İsteyen: {interaction.user.display_name}", icon_url=interaction.user.display_avatar.url)
        
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(BilgiKomutlariCog(bot))