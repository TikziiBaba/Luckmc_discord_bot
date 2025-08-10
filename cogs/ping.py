import discord
from discord.ext import commands
from discord import app_commands 

class Eglence(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    
    @app_commands.command(name="ping", description="Botun gecikme süresini gösterir.")
    async def ping(self, interaction: discord.Interaction):
        """Botun anlık gecikme süresini (latency) milisaniye cinsinden gönderir."""
        gecikme = round(self.bot.latency * 1000)
        
       
        await interaction.response.send_message(f'Pong! Gecikme sürem: {gecikme}ms 🏓')


async def setup(bot):
    await bot.add_cog(Eglence(bot))