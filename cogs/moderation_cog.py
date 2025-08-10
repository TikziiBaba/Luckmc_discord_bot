# cogs/moderation_cog.py

import discord
from discord.ext import commands
from discord import app_commands, TextChannel
import asyncio

class ModerationCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    
    @app_commands.command(name="temizle", description="Bir kanaldaki TÜM mesajları kanalı sıfırlayarak siler.")
    @app_commands.describe(kanal="Temizlenecek metin kanalı.")
    @app_commands.checks.has_permissions(manage_channels=True) 
    async def nuke_channel(self, interaction: discord.Interaction, kanal: TextChannel):
        await interaction.response.defer(ephemeral=True)

        try:
            
            original_position = kanal.position
            original_category = kanal.category

            
            new_channel = await kanal.clone(reason=f"'{interaction.user}' tarafından temizlendi.")
            
           
            await kanal.delete(reason=f"'{interaction.user}' tarafından temizlendi.")

            
            await new_channel.edit(position=original_position, category=original_category, reason="Kanal sıfırlandı.")

            
            await new_channel.send(f"✅ Bu kanal **{interaction.user.mention}** tarafından başarıyla sıfırlandı.", delete_after=5)
            
            await interaction.followup.send(f"✅ {new_channel.mention} kanalı başarıyla sıfırlandı.", ephemeral=True)

        except discord.Forbidden:
            await interaction.followup.send("❌ Hata: Botun 'Kanalları Yönet' yetkisi bulunmuyor.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Bir hata oluştu: {e}", ephemeral=True)


    
    @app_commands.command(name="sil", description="Bir kanalda belirtilen sayıda mesajı siler (En fazla 100).")
    @app_commands.describe(
        sayı="Silinecek mesaj sayısı (1-100 arası).",
        kanal="Mesajların silineceği kanal (isteğe bağlı, varsayılan: mevcut kanal)."
    )
    @app_commands.checks.has_permissions(manage_messages=True)
    async def purge_messages(self, interaction: discord.Interaction, sayı: app_commands.Range[int, 1, 100], kanal: TextChannel = None):
        
        target_channel = kanal or interaction.channel
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            deleted_messages = await target_channel.purge(limit=sayı)
            await interaction.followup.send(f"✅ {target_channel.mention} kanalından {len(deleted_messages)} adet mesaj başarıyla silindi.", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send(f"❌ Hata: Botun {target_channel.mention} kanalındaki 'Mesajları Yönet' yetkisi bulunmuyor.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Bir hata oluştu: {e}", ephemeral=True)


async def setup(bot: commands.Bot):
    """Bu cog'u bota ekleyen ana fonksiyon."""
    await bot.add_cog(ModerationCog(bot))