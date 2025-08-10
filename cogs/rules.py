import discord
from discord.ext import commands

class KurallarCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="kurallar")
    @commands.has_permissions(manage_guild=True) 
    async def send_rules_embed(self, ctx: commands.Context):
        """Sunucu kuralları panelini gönderir."""
        
        
        try:
            await ctx.message.delete()
        except discord.Forbidden:
            print("!kurallar komutunu silmek için 'Mesajları Yönet' izni gerekli.")

        
        embed = discord.Embed(
            description="Merhaba maceracı! Sunucumuzda keyifli ve adil bir ortamda vakit geçirmen için uyman gereken bazı temel kurallar aşağıda listelenmiştir.",
            color=discord.Color.green()
        )

        
        if ctx.guild.icon:
            embed.set_author(name="LuckMC Sunucusuna Hoş Geldiniz!", icon_url=ctx.guild.icon.url)
            embed.set_thumbnail(url=ctx.guild.icon.url)
        else:
            embed.set_author(name="LuckMC Sunucusuna Hoş Geldiniz!")

        
        kurallar_metni = (
            "✅ Oyunculara özel mesaj yoluyla reklam yapmak yasaktır.\n"
            "✅ Kişinin özel bilgilerini paylaşmak yasaktır.\n"
            "✅ Kanalları amacı dışında kullanmak yasaktır.\n"
            "✅ NSFW tarzı cinsel içerik paylaşımı yasaktır.\n"
            "✅ Kanalları kirletecek düzeyde flood/spam yapmak yasaktır.\n"
            "✅ Din, dil ve ırk ayrımı yapmak yasaktır.\n"
            "✅ Reklam içerikli mesaj göndermek yasaktır.\n"
            "✅ Sunucunun düzenini bozmak yasaktır.\n"
            "✅ Ses kanallarını trollemek, bass açmak yasaktır.\n"
            "✅ Yetkilileri gereksiz yere etiketlemek yasaktır.\n"
            "✅ DM üzerinden / Sohbet üzerinden başka sunuculara davet etmek yasaktır."
        )
        
        embed.add_field(name="🍀 Sunucu Kuralları", value=kurallar_metni, inline=False)
        
        onemli_not_metni = "LuckMC sunucusuna katılan herkes bu kuralları okumuş ve kabul etmiş sayılır."
        
        embed.add_field(name="📝 Önemli Not", value=onemli_not_metni, inline=False)
        
        adresler_metni = (
            "**Java & Bedrock:** `oyna.luckmc.net`\n"
            "**Website:** `www.luckmc.net`"
        )
        
        embed.add_field(name="🌍 Sunucu Adreslerimiz", value=adresler_metni, inline=False)
        
        embed.set_footer(text="LuckMC.net | Kurallara uymak herkesin sorumluluğundadır.")

       
        await ctx.send(embed=embed)

async def setup(bot: commands.Bot):
    await bot.add_cog(KurallarCog(bot))