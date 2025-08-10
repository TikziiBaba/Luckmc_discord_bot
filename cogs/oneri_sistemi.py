import discord
from discord.ext import commands
from discord import app_commands, ui, ButtonStyle, TextStyle, TextChannel

from utils.config_manager import load_suggestion_config, save_suggestion_config


class SuggestionVoteView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def update_votes(self, interaction: discord.Interaction, vote_type: str):
        """Oyları güncelleyen ve embed'i düzenleyen merkezi fonksiyon."""
        
       
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ Bu oylamayı sadece 'Mesajları Yönet' yetkisine sahip kişiler kullanabilir.", ephemeral=True)
            return

        original_embed = interaction.message.embeds[0]
        new_embed = original_embed.copy()
        
        accept_count = 0
        reject_count = 0
        
        
        for i, field in enumerate(new_embed.fields):
            if "Kabul Edilen Oylar" in field.name:
                accept_count = int(field.value.strip("*"))
            elif "Reddedilen Oylar" in field.name:
                reject_count = int(field.value.strip("*"))

       
        if vote_type == "accept":
            accept_count += 1
        elif vote_type == "reject":
            reject_count += 1

        
        for i, field in enumerate(new_embed.fields):
            if "Kabul Edilen Oylar" in field.name:
                new_embed.set_field_at(i, name="✅ Kabul Edilen Oylar", value=f"**{accept_count}**", inline=True)
            elif "Reddedilen Oylar" in field.name:
                new_embed.set_field_at(i, name="❌ Reddedilen Oylar", value=f"**{reject_count}**", inline=True)

       
        await interaction.response.edit_message(embed=new_embed)

    @ui.button(label="Kabul Et", style=ButtonStyle.green, emoji="✅", custom_id="suggestion_accept_v2")
    async def accept_button(self, interaction: discord.Interaction, button: ui.Button):
        await self.update_votes(interaction, "accept")

    @ui.button(label="Reddet", style=ButtonStyle.danger, emoji="❌", custom_id="suggestion_reject_v2")
    async def reject_button(self, interaction: discord.Interaction, button: ui.Button):
        await self.update_votes(interaction, "reject")



class SuggestionModal(ui.Modal, title="✍️ Yeni Öneri Oluştur"):
    def __init__(self, bot_instance: commands.Bot):
        super().__init__()
        self.bot = bot_instance
        self.suggestion_text = ui.TextInput(label="Öneriniz", style=TextStyle.paragraph, placeholder="Lütfen buraya harika önerinizi yazın...", required=True, min_length=5, max_length=2000)
        self.add_item(self.suggestion_text)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        config = load_suggestion_config()
        guild_id_str = str(interaction.guild_id)

        if guild_id_str not in config or "log_channel_id" not in config[guild_id_str]:
            await interaction.followup.send("❌ Öneri sistemi bu sunucuda düzgün ayarlanmamış.", ephemeral=True)
            return

        log_channel = self.bot.get_channel(config[guild_id_str].get("log_channel_id"))
        if not log_channel:
            await interaction.followup.send("❌ Ayarlanan öneri log kanalı bulunamadı.", ephemeral=True)
            return
        
        log_embed = discord.Embed(
            title="📝 Yeni Öneri",
            description=f">>> {self.suggestion_text.value}",
            color=discord.Color.blue()
        )
        suggester_name = interaction.user.global_name or interaction.user.name
        log_embed.set_author(name=f"{suggester_name} (@{interaction.user.name})", icon_url=interaction.user.display_avatar.url)
        
        log_embed.add_field(name="✅ Kabul Edilen Oylar", value="**0**", inline=True)
        log_embed.add_field(name="❌ Reddedilen Oylar", value="**0**", inline=True)
        
        log_embed.set_footer(text=f"Öneren ID: {interaction.user.id}")
        log_embed.timestamp = discord.utils.utcnow()

        try:
            await log_channel.send(embed=log_embed, view=SuggestionVoteView())
            await interaction.followup.send("✅ Öneriniz başarıyla alındı ve oylamaya sunuldu!", ephemeral=True)
        except Exception as e:
            print(f"Öneri log kanalına gönderirken hata: {e}")
            await interaction.followup.send("❌ Önerinizi gönderilirken bir hata oluştu.", ephemeral=True)


class SuggestionView(ui.View):
    def __init__(self, bot_instance: commands.Bot):
        super().__init__(timeout=None)
        self.bot = bot_instance

    @ui.button(label="🍀 Öneri Yap", style=ButtonStyle.success, custom_id="persistent_suggestion_button_v2")
    async def suggest_button_callback(self, interaction: discord.Interaction, button: ui.Button):
        modal = SuggestionModal(bot_instance=self.bot)
        await interaction.response.send_modal(modal)


class SuggestionCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        bot.add_view(SuggestionView(bot))
        bot.add_view(SuggestionVoteView())

   
    @app_commands.command(name="setupöneri", description="Öneri sistemi için kanalları ayarlar.")
    @app_commands.describe(
        öneri_kanalı="Önerilerin yapılacağı (butonun gönderileceği) kanal.",
        log_kanalı="Yapılan önerilerin oylamaya sunulacağı kanal."
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def setupöneri(self, interaction: discord.Interaction, öneri_kanalı: TextChannel, log_kanalı: TextChannel):
        await interaction.response.defer(ephemeral=True)
        config = load_suggestion_config()
        guild_id_str = str(interaction.guild.id)
        config[guild_id_str] = { "suggestion_channel_id": öneri_kanalı.id, "log_channel_id": log_kanalı.id }
        save_suggestion_config(config)

        view_to_send = SuggestionView(self.bot)
        embed = discord.Embed(
            title=f"👋 {interaction.guild.name} Öneri ",
            description="Fikirlerinizi ve önerilerinizi bizimle paylaşarak sunucumuzun gelişimine katkıda bulunabilirsiniz!\n\nAşağıdaki `🍀 Öneri Yap` butonuna tıklayarak düşüncelerinizi doğrudan yetkililere iletebilirsiniz.",
            color=discord.Color.green()
        )
        if interaction.guild.icon: embed.set_thumbnail(url=interaction.guild.icon.url)
        embed.set_footer(text="LuckMC.net | Kurallara uymak herkesin sorumluluğundadır.")
        
        try:
            await öneri_kanalı.send(embed=embed, view=view_to_send)
            await interaction.followup.send(f"✅ Öneri sistemi başarıyla ayarlandı!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Buton mesajı gönderilemedi: {e}", ephemeral=True)

    @setupöneri.error
    async def setupöneri_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message("❌ Bu komutu kullanmak için **Yönetici** yetkilerine sahip olmalısınız.", ephemeral=True)
        else:
            await interaction.response.send_message(f"🤷 Bilinmeyen bir hata oluştu: {error}", ephemeral=True)

async def setup(bot: commands.Bot):
    await bot.add_cog(SuggestionCog(bot))