# cogs/ip_cog.py

import discord
from discord.ext import commands

class IPCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="ip", aliases=['serverip', 'adres'])
    async def ip_command(self, ctx: commands.Context):
        """Sunucu IP adresini ve diğer bilgileri gösteren bir embed gönderir."""
        
        ip_embed = discord.Embed(
            title=":four_leaf_clover: LuckMC Sunucu Bilgileri",
            description="Sunucumuza bağlanmak için aşağıdaki bilgileri kullanabilirsiniz. Herkes Davetlidir!",
            color=discord.Color.green()
        )
        
        if ctx.guild.icon:
            ip_embed.set_thumbnail(url=ctx.guild.icon.url)
            
        
        ip_embed.add_field(
            name=":computer: Sunucu Adresi",
            value="`oyna.luckmc.net`",
            inline=False
        )
        
        
        ip_embed.add_field(
            name=":star: Sürüm",
            value="Ana Sürüm: `1.21.5`\nDesteklenen Sürümler: `1.20.x - 1.21.x`",
            inline=False
        )
        
        ip_embed.set_footer(text="LuckMC.net | Kurallara uymak herkesin sorumluluğundadır.")
        
        await ctx.send(embed=ip_embed)


async def setup(bot: commands.Bot):
    """Bu cog'u bota ekleyen ana fonksiyon."""
    await bot.add_cog(IPCog(bot))