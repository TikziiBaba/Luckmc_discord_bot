# cogs/bt.py (Manuel Kontrollü Versiyon)

import discord
from discord.ext import commands
from discord import app_commands
import os
import sys

class YoneticiCog(commands.Cog):
    """Sadece bot sahibi tarafından kullanılabilecek özel yönetici komutlarını içerir."""
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="bt", description="Botu, kod değişikliklerini alacak şekilde tamamen yeniden başlatır.")
   
    async def reboot_bot(self, interaction: discord.Interaction):
        """
        Botu yeniden başlatır.
        İzin kontrolü artık bu fonksiyonun içinde yapılıyor.
        """
       
        if interaction.user.id != self.bot.owner_id:
            await interaction.response.send_message("❌ Bu komutu sadece botun sahibi kullanabilir.", ephemeral=True)
            return 

        
        await interaction.response.send_message("✅ Bot yeniden başlatılıyor...", ephemeral=True)
        
        print(f"--- {interaction.user.name} tarafından yeniden başlatma komutu verildi. ---")
        
        await self.bot.close()
        os.execv(sys.executable, ['python'] + sys.argv)

   

async def setup(bot: commands.Bot):
    await bot.add_cog(YoneticiCog(bot))