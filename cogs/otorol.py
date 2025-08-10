import discord
from discord.ext import commands
from discord import app_commands
import json
import os

class OtorolSistemi(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config_file = 'otorol_config.json'
        self.config = self._load_config()

    def _load_config(self):
        
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        return {}

    def _save_config(self):
        
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)

    
    @app_commands.command(name="otorol-ayarla", description="Sunucuya yeni katılan üyelere verilecek rolü ayarlar.")
    @app_commands.default_permissions(manage_guild=True) 
    @app_commands.describe(rol="Yeni üyelere otomatik olarak verilecek rol.")
    async def otorol_ayarla(self, interaction: discord.Interaction, rol: discord.Role):
        
        
        if rol >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                f"❌ **Hata:** `{rol.name}` rolü benim en yüksek rolümden daha yukarıda veya aynı seviyede. "
                "Bu rolü verebilmem için benim rolümü sunucu ayarlarından bu rolün üzerine taşımalısınız.",
                ephemeral=True
            )
            return
            
       
        guild_id = str(interaction.guild.id)
        self.config[guild_id] = {'otorol_id': rol.id}
        self._save_config()

        await interaction.response.send_message(
            f"✅ **Başarılı!** Artık sunucuya yeni katılan her üyeye **{rol.mention}** rolü otomatik olarak verilecek.",
            ephemeral=True
        )

    
    @app_commands.command(name="otorol-kapat", description="Otorol sistemini devre dışı bırakır.")
    @app_commands.default_permissions(manage_guild=True)
    async def otorol_kapat(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)
        if guild_id in self.config:
            del self.config[guild_id]
            self._save_config()
            await interaction.response.send_message(
                "✅ Otorol sistemi başarıyla kapatıldı. Artık yeni üyelere rol verilmeyecek.",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "❌ Bu sunucuda zaten aktif bir otorol ayarı bulunmuyor.",
                ephemeral=True
            )

    
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
       
        if member.bot:
            return

       
        guild_id = str(member.guild.id)
        if guild_id not in self.config:
            return

       
        rol_id = self.config[guild_id]['otorol_id']
        rol = member.guild.get_role(rol_id)

        
        if rol:
            try:
                await member.add_roles(rol, reason="Otorol Sistemi")
                print(f"'{member.name}' adlı kullanıcıya '{rol.name}' rolü verildi.")
            except discord.Forbidden:
                print(f"HATA: '{member.guild.name}' sunucusunda '{member.name}' adlı kullanıcıya rol verme izni yok. Rol hiyerarşisini kontrol edin.")
            except Exception as e:
                print(f"Bir hata oluştu: {e}")
        else:
            print(f"HATA: '{member.guild.name}' sunucusunda ayarlanan otorol (ID: {rol_id}) bulunamadı.")



async def setup(bot: commands.Bot):
    await bot.add_cog(OtorolSistemi(bot))