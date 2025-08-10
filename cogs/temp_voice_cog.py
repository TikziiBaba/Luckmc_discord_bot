import discord
from discord.ext import commands
from discord import app_commands, ui, ButtonStyle, VoiceChannel, CategoryChannel, TextChannel, PermissionOverwrite
import asyncio
import sqlite3

from utils.config_manager import load_temp_voice_config, save_temp_voice_config


def get_possessive_name(name: str) -> str:
    
    vowels = "aeıioöuü"; kalin_vowels = "aıou"
    last_vowel = next((char for char in reversed(name.lower()) if char in vowels), None)
    if last_vowel is None: return f"{name}'in"
    if name[-1] in vowels: suffix = "'nın" if last_vowel in kalin_vowels else "'nin"
    else:
        if last_vowel in "aı": suffix = "'ın"
        elif last_vowel in "ei": suffix = "'in"
        elif last_vowel in "ou": suffix = "'un"
        else: suffix = "'ün"
    return f"{name}{suffix}"

class UserSelect(ui.UserSelect):
    def __init__(self, voice_channel: VoiceChannel):
        super().__init__(placeholder="Odaya eklenecek üyeyi seçin...", min_values=1, max_values=10)
        self.voice_channel = voice_channel
    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        for user in self.values:
            await self.voice_channel.set_permissions(user, connect=True, reason=f"{interaction.user.name} tarafından odaya eklendi.")
        await interaction.followup.send(f"{len(self.values)} üye odaya başarıyla eklendi!", ephemeral=True)

class UserSelectView(ui.View):
    def __init__(self, voice_channel: VoiceChannel):
        super().__init__(timeout=180); self.add_item(UserSelect(voice_channel))

class LimitModal(ui.Modal, title="Oda Limiti Belirle"):
    limit_input = ui.TextInput(label="Yeni Oda Limiti", placeholder="1-99 arası bir sayı girin...", required=True, min_length=1, max_length=2)
    def __init__(self, voice_channel: VoiceChannel):
        super().__init__(); self.voice_channel = voice_channel
    async def on_submit(self, interaction: discord.Interaction):
        try:
            limit = int(self.limit_input.value)
            if not 0 < limit < 100:
                await interaction.response.send_message("❌ Lütfen 1 ile 99 arasında bir sayı girin.", ephemeral=True); return
            await self.voice_channel.edit(user_limit=limit)
            await interaction.response.send_message(f"✅ Oda limiti başarıyla **{limit}** olarak ayarlandı!", ephemeral=True)
        except Exception as e: await interaction.response.send_message(f"❌ Bir hata oluştu: {e}", ephemeral=True)

class UserKickSelect(ui.Select):
    def __init__(self, voice_channel: VoiceChannel, options: list):
        super().__init__(placeholder="Odadan çıkarılacak üyeyi seçin...", min_values=1, max_values=len(options), options=options)
        self.voice_channel = voice_channel
    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        removed_members = []
        for user_id in self.values:
            member = interaction.guild.get_member(int(user_id))
            if member:
                await self.voice_channel.set_permissions(member, overwrite=None, reason=f"{interaction.user.name} tarafından odadan çıkarıldı.")
                removed_members.append(member.mention)
                if member.voice and member.voice.channel == self.voice_channel:
                    await member.move_to(None, reason="Oda sahibi tarafından odadan çıkarıldı.")
        if removed_members:
            await interaction.followup.send(f"Başarıyla çıkarılan üyeler: {', '.join(removed_members)}", ephemeral=True)

class UserKickView(ui.View):
    def __init__(self, voice_channel: VoiceChannel, owner_id: int):
        super().__init__(timeout=180)
        kickable_members = [
            discord.SelectOption(label=target.display_name, value=str(target.id), emoji="👤")
            for target, perms in voice_channel.overwrites.items()
            if isinstance(target, discord.Member) and perms.connect is True and not target.guild_permissions.manage_channels and target.id != owner_id
        ]
        if kickable_members: self.add_item(UserKickSelect(voice_channel, kickable_members))


class ControlPanelView(ui.View):
    
    def __init__(self, owner_id: int, voice_channel_id: int):
        super().__init__(timeout=None)
        self.owner_id = owner_id
        self.voice_channel_id = voice_channel_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("❌ Bu paneli sadece odayı oluşturan kişi kullanabilir.", ephemeral=True)
            return False
        return True

    
    @ui.button(label="Odayı Kilitle/Aç", style=ButtonStyle.secondary, emoji="🔐", custom_id="tempvoice_lock_v3")
    async def lock_unlock(self, interaction: discord.Interaction, button: ui.Button):
        voice_channel = interaction.guild.get_channel(self.voice_channel_id)
        if not voice_channel: return await interaction.response.send_message("❌ Oda artık mevcut değil.", ephemeral=True)

        is_locked = voice_channel.overwrites_for(interaction.guild.default_role).connect is False
        new_lock_state = not is_locked
        
        await voice_channel.set_permissions(interaction.guild.default_role, connect=not new_lock_state)
        button.emoji = "🔐" if new_lock_state else "🔓"
        await interaction.response.edit_message(view=self)
        await interaction.followup.send(f"Oda {'kilitlendi' if new_lock_state else 'kilidi açıldı'}.", ephemeral=True)
    
    @ui.button(label="Üye Ekle", style=ButtonStyle.primary, emoji="➕", custom_id="tempvoice_add_v3")
    async def add_member(self, interaction: discord.Interaction, button: ui.Button):
        voice_channel = interaction.guild.get_channel(self.voice_channel_id)
        if not voice_channel: return await interaction.response.send_message("❌ Oda artık mevcut değil.", ephemeral=True)
        await interaction.response.send_message("Kimi odaya eklemek istersin?", view=UserSelectView(voice_channel), ephemeral=True)
        
    @ui.button(label="Üye Çıkart", style=ButtonStyle.danger, emoji="✖️", custom_id="tempvoice_kick_v3")
    async def kick_member(self, interaction: discord.Interaction, button: ui.Button):
        voice_channel = interaction.guild.get_channel(self.voice_channel_id)
        if not voice_channel: return await interaction.response.send_message("❌ Oda artık mevcut değil.", ephemeral=True)
        
        view = UserKickView(voice_channel, self.owner_id)
        if not view.children: return await interaction.response.send_message("❌ Odadan çıkarılabilecek kimse yok.", ephemeral=True)
        await interaction.response.send_message("Kimi odadan çıkarmak istersin?", view=view, ephemeral=True)

    @ui.button(label="Limit Belirle", style=ButtonStyle.primary, emoji="📊", custom_id="tempvoice_limit_v3")
    async def set_limit(self, interaction: discord.Interaction, button: ui.Button):
        voice_channel = interaction.guild.get_channel(self.voice_channel_id)
        if not voice_channel: return await interaction.response.send_message("❌ Oda artık mevcut değil.", ephemeral=True)
        await interaction.response.send_modal(LimitModal(voice_channel))

class TempVoiceCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = sqlite3.connect("luckmc_bot.db")
        self.cursor = self.db.cursor()
        self._setup_database()
        self.bot.add_view(ControlPanelView(owner_id=0, voice_channel_id=0))


    def _setup_database(self):
        self.cursor.execute('CREATE TABLE IF NOT EXISTS temp_voice_channels (channel_id INTEGER PRIMARY KEY, guild_id INTEGER NOT NULL, owner_id INTEGER NOT NULL, panel_channel_id INTEGER NOT NULL, panel_message_id INTEGER NOT NULL)')
        self.db.commit()

    @commands.Cog.listener()
    async def on_ready(self):
        await self.bot.wait_until_ready()
        print("Geçici ses kanalları kontrol ediliyor...")
        self.cursor.execute("SELECT channel_id, panel_channel_id, panel_message_id FROM temp_voice_channels")
        all_temp_channels = self.cursor.fetchall()
        for ch_id, p_ch_id, p_msg_id in all_temp_channels:
            channel = self.bot.get_channel(ch_id)
            if channel is None or len(channel.members) == 0:
                if channel:
                    try: await channel.delete(reason="Bot yeniden başlatıldı, oda boş.")
                    except discord.Forbidden: print(f"Hata: {ch_id} kanalını silme izni yok.")
                panel_channel = self.bot.get_channel(p_ch_id)
                if panel_channel:
                    try: 
                        panel_message = await panel_channel.fetch_message(p_msg_id)
                        await panel_message.delete()
                    except (discord.NotFound, discord.Forbidden): pass
                self.cursor.execute("DELETE FROM temp_voice_channels WHERE channel_id = ?", (ch_id,))
                self.db.commit()
                print(f"Eski/boş geçici kanal temizlendi: {ch_id}")

    @app_commands.command(name="setupözeloda", description="Özel oda sistemini kurar.")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def setup_temp_voice(self, interaction: discord.Interaction, creator_kanali: VoiceChannel, kategori: CategoryChannel, panel_kanali: TextChannel):
        await interaction.response.defer(ephemeral=True)
        config = load_temp_voice_config(); guild_id = str(interaction.guild_id)
        config[guild_id] = {"creator_channel_id": creator_kanali.id, "category_id": kategori.id, "panel_channel_id": panel_kanali.id}
        save_temp_voice_config(config)
        await interaction.followup.send(f"✅ **Özel Oda Sistemi Ayarlandı!**")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if member.bot: return
        config = load_temp_voice_config(); guild_id = str(member.guild.id)
        guild_config = config.get(guild_id)
        if not guild_config: return
        creator_channel_id = guild_config.get("creator_channel_id")
        
        if after.channel and after.channel.id == creator_channel_id:
            category_id, panel_channel_id = guild_config.get("category_id"), guild_config.get("panel_channel_id")
            category = member.guild.get_channel(category_id)
            panel_channel = member.guild.get_channel(panel_channel_id)
            if not category or not panel_channel: return
            try:
                possessive_name = get_possessive_name(member.display_name)
                overwrites = {
                    member.guild.default_role: discord.PermissionOverwrite(connect=False),
                    member: discord.PermissionOverwrite(manage_channels=True, connect=True, move_members=True)
                }
                new_channel = await category.create_voice_channel(name=f"⚡ {possessive_name} Odası", overwrites=overwrites)
                
                panel_embed = discord.Embed(title=f"🎧 {possessive_name} Oda Kontrol Paneli", color=discord.Color.green())
                panel_embed.add_field(name="Oda Sahibi", value=member.mention, inline=False)
                panel_embed.add_field(name="Ses Kanalı", value=new_channel.mention, inline=False)
                panel_embed.set_footer(text="Bu panelden tamamen size özel odanızı yönetebilirsiniz.")
                
                
                panel_message = await panel_channel.send(embed=panel_embed, view=ControlPanelView(owner_id=member.id, voice_channel_id=new_channel.id))
                
                self.cursor.execute("INSERT INTO temp_voice_channels (channel_id, guild_id, owner_id, panel_channel_id, panel_message_id) VALUES (?, ?, ?, ?, ?)",
                                    (new_channel.id, member.guild.id, member.id, panel_channel.id, panel_message.id))
                self.db.commit()
                await member.move_to(new_channel)
            except Exception as e:
                print(f"Özel oda oluşturulurken bir hata oluştu: {e}")

        if before.channel:
            self.cursor.execute("SELECT panel_channel_id, panel_message_id FROM temp_voice_channels WHERE channel_id = ?", (before.channel.id,))
            result = self.cursor.fetchone()
            if result and (not before.channel.members):
                try:
                    panel_channel_id, panel_message_id = result[0], result[1]
                    panel_channel = member.guild.get_channel(panel_channel_id)
                    if panel_channel and panel_message_id:
                        try:
                            panel_message = await panel_channel.fetch_message(panel_message_id)
                            await panel_message.delete()
                        except discord.NotFound: pass
                    await before.channel.delete(reason="Oda boşaldı.")
                    self.cursor.execute("DELETE FROM temp_voice_channels WHERE channel_id = ?", (before.channel.id,))
                    self.db.commit()
                except Exception as e:
                    print(f"Özel oda silinirken bir hata oluştu: {e}")

async def setup(bot: commands.Bot):
    await bot.add_cog(TempVoiceCog(bot))