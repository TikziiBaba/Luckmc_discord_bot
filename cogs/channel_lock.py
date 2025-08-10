import discord
from discord.ext import commands
from discord import app_commands, Role, PermissionOverwrite
import datetime
import os

class KanalYonetimCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="kilit", description="Kanalı yetkililer hariç tüm rollere kilitler.")
    @app_commands.default_permissions(manage_channels=True)
    async def kilit(self, interaction: discord.Interaction):
        kanal = interaction.channel

       
        role_id_str = os.getenv("YETKILI_ROL_ID")
        if not role_id_str:
            return await interaction.response.send_message(
                "❌ **Hata:** `YETKILI_ROL_ID` ayarı `.env` dosyasında bulunamadı.", ephemeral=True)

        try:
            hariç_tutulan_rol = interaction.guild.get_role(int(role_id_str))
            if not hariç_tutulan_rol:
                raise ValueError
        except (ValueError, TypeError):
             return await interaction.response.send_message(
                f"❌ `.env` dosyasında belirtilen rol (ID: {role_id_str}) bu sunucuda bulunamadı.", ephemeral=True)
        
        
        await interaction.response.defer()

        
        kilitlenen_rol_sayisi = 0
        try:
            for role in interaction.guild.roles:
               
                if role.is_default() or role == hariç_tutulan_rol or role.permissions.administrator:
                    continue

                
                overwrite = kanal.overwrites_for(role)
                overwrite.send_messages = False
                overwrite.add_reactions = False
                
                await kanal.set_permissions(role, overwrite=overwrite, reason=f"Kanal kilitlendi, {interaction.user.name}")
                kilitlenen_rol_sayisi += 1

            
            await kanal.set_permissions(
                interaction.guild.default_role,
                send_messages=False,
                add_reactions=False,
                reason=f"Kanal {interaction.user.name} tarafından kilitlendi."
            )
            
            await kanal.set_permissions(
                hariç_tutulan_rol,
                send_messages=True,
                add_reactions=True,
                reason="Kanal kilitlendi, bu rol hariç tutuldu."
            )

        except discord.Forbidden:
            return await interaction.followup.send("❌ İzinleri düzenleme yetkim yok. Lütfen rol hiyerarşisini kontrol edin.", ephemeral=True)
            
        embed = discord.Embed(
            title="🔒 Kanal Kilitlendi",
            description="Bu kanal geçici süreliğine dondurulmuştur.\n"
                        "Gerekli görüldüğünde yetkililer tarafından tekrar açılacaktır.",
            color=discord.Color.red(),
            timestamp=datetime.datetime.now()
        )
        embed.set_footer(text=f"İşlemi yapan: {interaction.user.display_name}")
        await interaction.followup.send(embed=embed)


    @app_commands.command(name="kilit-aç", description="Kanal kilidini açar ve herkesin konuşmasına izin verir.")
    @app_commands.default_permissions(manage_channels=True)
    async def kilit_ac(self, interaction: discord.Interaction):
        kanal = interaction.channel
        
        await interaction.response.defer()

        try:
            # Kanala özel olarak atanmış tüm rol izinlerini temizle
            # Bu, kanalın izinleri tekrar kategoriden miras almasını sağlar
            for role in interaction.guild.roles:
                if role in kanal.overwrites:
                     await kanal.set_permissions(role, overwrite=None, reason=f"Kanal kilidi açıldı, {interaction.user.name}")
            
            # @everyone için de sıfırla
            await kanal.set_permissions(interaction.guild.default_role, overwrite=None, reason=f"Kanal kilidi açıldı, {interaction.user.name}")

        except discord.Forbidden:
            return await interaction.followup.send("❌ İzinleri düzenleme yetkim yok.", ephemeral=True)

        embed = discord.Embed(
            title="🔓 Kanal Kilidi Açıldı",
            description=f"Bu kanalın kilidi {interaction.user.mention} tarafından açılmıştır.\n"
                        "Artık herkes mesaj gönderebilir.",
            color=discord.Color.green(),
            timestamp=datetime.datetime.now()
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(KanalYonetimCog(bot))