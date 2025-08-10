import discord
from discord.ext import commands
from discord import app_commands
import os
import asyncio

class TopluRolCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="hrv", description="Sunucudaki tüm üyelere belirlenen rolü verir. (Sadece Bot Sahibi)")
    
    async def hrv(self, interaction: discord.Interaction):
        """Sunucudaki tüm üyelere .env'de tanımlanmış rolü verir."""
        
        
        if interaction.user.id != self.bot.owner_id:
            await interaction.response.send_message("❌ Bu komutu sadece botun sahibi kullanabilir.", ephemeral=True)
            return 

        await interaction.response.defer(ephemeral=True, thinking=True)

        
        role_id_str = os.getenv("HRV_ROLE_ID")
        if not role_id_str or not role_id_str.isdigit():
            await interaction.followup.send(
                "❌ **Hata:** `HRV_ROLE_ID` adlı ayar `.env` dosyasında bulunamadı veya geçersiz.",
                ephemeral=True
            )
            return

        role_id = int(role_id_str)
        role_to_give = interaction.guild.get_role(role_id)

       
        if not role_to_give:
            await interaction.followup.send(
                f"❌ **Hata:** `.env` dosyasında belirtilen rol (ID: {role_id}) bu sunucuda bulunamadı.",
                ephemeral=True
            )
            return

       
        if interaction.guild.me.top_role <= role_to_give:
            await interaction.followup.send(
                f"❌ **Hata:** `{role_to_give.name}` rolünü verebilmem için benim rolümün bu rolden daha yukarıda olması gerekiyor.",
                ephemeral=True
            )
            return

        
        success_count = 0; fail_count = 0; already_have_count = 0
        all_members = interaction.guild.members

        for i, member in enumerate(all_members):
            if member.bot: continue
            if role_to_give in member.roles:
                already_have_count += 1
                continue
            try:
                await member.add_roles(role_to_give, reason=f"/hrv komutu ile eklendi ({interaction.user.name})")
                success_count += 1
            except discord.Forbidden:
                fail_count += 1
            except Exception as e:
                fail_count += 1
                print(f"Bilinmeyen hata: {member.name} - {e}")
            if (i + 1) % 50 == 0:
                await asyncio.sleep(1)

       
        await interaction.followup.send(
            f"✅ **Toplu Rol Verme İşlemi Tamamlandı!**\n\n"
            f"- **Başarıyla Rol Verilen:** `{success_count}` üye\n"
            f"- **Zaten Role Sahip Olan:** `{already_have_count}` üye\n"
            f"- **Başarısız Olan:** `{fail_count}` üye",
            ephemeral=True
        )

async def setup(bot: commands.Bot):
    await bot.add_cog(TopluRolCog(bot))