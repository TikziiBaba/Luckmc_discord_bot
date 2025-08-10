# cogs/sevgi_cog.py
import discord
from discord.ext import commands


class SevgiCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

  
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        
        if message.author == self.bot.user:
            return

        
        if self.bot.user.mentioned_in(message) and "bizi seviyor musun" in message.content.lower():
            try:
                
                await message.channel.send("luckmc sizleri çok seviyor çikolatalı kurabiyelerim")
            except discord.Forbidden:
                
                print(f"Hata: '{message.channel.name}' kanalına mesaj gönderme iznim yok.")
            except Exception as e:
                print(f"Beklenmedik bir hata oluştu: {e}")


async def setup(bot: commands.Bot):
    await bot.add_cog(SevgiCog(bot))