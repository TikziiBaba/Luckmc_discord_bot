import os
import discord
from discord.ext import commands
from discord import app_commands


class Yonetim(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    
    @commands.is_owner() 
    @app_commands.command(name="reload", description="Belirtilen bir cog dosyasını yeniden yükler.")
    @app_commands.describe(cog="Yeniden yüklenecek cog'un adı (örn: eglence)")
    async def reload(self, interaction: discord.Interaction, cog: str):
        """Bir cog'u yeniden yükler ve anında değişikliklerin aktif olmasını sağlar."""
        
        await interaction.response.defer(ephemeral=True)

        try:
            await self.bot.reload_extension(f"cogs.{cog}")
            print(f"'{cog}' adlı cog başarıyla yeniden yüklendi.")
            await interaction.followup.send(f"✅ `{cog}` adlı cog başarıyla yeniden yüklendi.")
        
        except commands.ExtensionNotFound:
            await interaction.followup.send(f"❌ `{cog}` adında bir cog bulunamadı.")
        except commands.NoEntryPointError:
            await interaction.followup.send(f"❌ `{cog}` cog'u `setup` fonksiyonu olmadan yüklenemez.")
        except commands.ExtensionError as e:
            print(f"'{cog}' cog'u yüklenirken hata oluştu: {e}")
            await interaction.followup.send(f"❌ `{cog}` cog'u yüklenirken bir hata oluştu:\n```py\n{e}\n```")


    @reload.autocomplete('cog')
    async def reload_autocomplete(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        cogs = [filename[:-3] for filename in os.listdir('./cogs') if filename.endswith('.py')]
        return [
            app_commands.Choice(name=cog_name, value=cog_name)
            for cog_name in cogs if current.lower() in cog_name.lower()
        ]

async def setup(bot):
    await bot.add_cog(Yonetim(bot))