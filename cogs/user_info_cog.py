# cogs/user_info_cog.py

import discord
from discord.ext import commands
from discord import app_commands
import datetime

class UserInfoCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="discordtime", description="Sizin veya bir üyenin Discord ve sunucuya katılım bilgilerini gösterir.")
    @app_commands.describe(üye="Bilgilerini görmek istediğiniz üye (isteğe bağlı).")
    async def discordtime(self, interaction: discord.Interaction, üye: discord.Member = None):
        """
        Kullanıcının Discord'a ve sunucuya katılma süresini gösteren bir embed oluşturur.
        """
        
        target_member = üye or interaction.user

        
        now = datetime.datetime.now(datetime.timezone.utc)

        
        time_on_server = now - target_member.joined_at
        days = time_on_server.days
        
        hours, remainder = divmod(time_on_server.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        
       
        embed = discord.Embed(
            title=f"⏳ {target_member.display_name} Zaman Bilgileri",
            color=discord.Color.green()
        )

       
        if target_member.display_avatar:
            embed.set_thumbnail(url=target_member.display_avatar.url)

        
        embed.add_field(
            name="🎂 Hesap Oluşturma Tarihi",
           
            value=f"<t:{int(target_member.created_at.timestamp())}:F> (<t:{int(target_member.created_at.timestamp())}:R>)",
            inline=False
        )

        
        embed.add_field(
            name="➡️ Sunucuya Katılma Tarihi",
            value=f"<t:{int(target_member.joined_at.timestamp())}:F> (<t:{int(target_member.joined_at.timestamp())}:R>)",
            inline=False
        )
        
        
        embed.add_field(
            name="🕰️ Sunucudaki Süresi",
            value=f"{days} gün, {hours} saat, {minutes} dakika",
            inline=False
        )

     
        embed.set_footer(text="LuckMC.net | Kurallara uymak herkesin sorumluluğundadır.")

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    """Bu cog'u bota ekleyen ana fonksiyon."""
    await bot.add_cog(UserInfoCog(bot))