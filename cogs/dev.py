# cogs/dev.py

import discord
from discord.ext import commands


class DevCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="dev", aliases=['developer'])
    async def dev_command(self, ctx: commands.Context):
        """Botun geliştiricisi hakkında bilgi verir."""
    
        
        dev_embed = discord.Embed(
            title=":four_leaf_clover: LuckMC Bot Geliştiricisi",
            description=f"Bu bot <@823242995859062864> tarafından geliştirilmiştir.",
            color=discord.Color.green()
        )
        
        
        if ctx.guild.icon:
            dev_embed.set_thumbnail(url=ctx.guild.icon.url)
            
        # İletişim Alanı
        dev_embed.add_field(
            name=":computer: İletişim",
            value="`https://bekirr.dev`",
            inline=False
        )
        
        dev_embed.set_footer(text="Bu Bot 💙 ile geliştirilmiştir.")
        
       
        await ctx.send(embed=dev_embed)



async def setup(bot: commands.Bot):
    
    await bot.add_cog(DevCog(bot))