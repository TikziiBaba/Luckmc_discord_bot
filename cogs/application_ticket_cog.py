import discord
from discord.ext import commands, tasks
from discord import app_commands, ui, ButtonStyle, TextChannel, Role, CategoryChannel, PermissionOverwrite
import datetime
import sqlite3
import asyncio


class TicketControlView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="Bileti Kapat", style=ButtonStyle.danger, custom_id="close_ticket_button_v2")
    async def close_ticket(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer()
        bot_cog = interaction.client.get_cog("BasvuruSistemiCog")
        if not bot_cog: return await interaction.followup.send("❌ Sistemde bir hata oluştu (Cog bulunamadı).")
        
        db, cursor = bot_cog.get_db_connection()
        try:
            settings = bot_cog.get_settings(interaction.guild.id, cursor)
            if not settings or not settings.get("closed_category_id"):
                await interaction.followup.send("❌ Kapatılmış bilet kategorisi ayarlanmamış.", ephemeral=True); return
            
            closed_category = interaction.guild.get_channel(settings["closed_category_id"])
            if not closed_category:
                await interaction.followup.send("❌ Kapatılmış bilet kategorisi bulunamadı.", ephemeral=True); return

            cursor.execute("SELECT owner_id, ticket_id FROM tickets WHERE channel_id = ?", (interaction.channel.id,))
            ticket_data = cursor.fetchone()
            if not ticket_data: return

            owner_id, ticket_id = ticket_data['owner_id'], ticket_data['ticket_id']
            owner = interaction.guild.get_member(owner_id)
            owner_name = owner.name if owner else f"ayrilan-uye-{owner_id}"
            new_name = f"kapandı-{owner_name}-{ticket_id}"
            
            staff_role_id = settings.get("staff_role_id")
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None

            overwrites = interaction.channel.overwrites
            overwrites[interaction.guild.default_role] = PermissionOverwrite(read_messages=False)
            overwrites[interaction.guild.me] = PermissionOverwrite(read_messages=True)
            if staff_role: overwrites[staff_role] = PermissionOverwrite(read_messages=True, send_messages=False)
            if owner: overwrites[owner] = PermissionOverwrite(read_messages=False)

            await interaction.channel.edit(
                name=new_name,
                category=closed_category,
                overwrites=overwrites,
                reason=f"Bileti kapatan: {interaction.user.name}"
            )
            
            await interaction.message.edit(view=None)

            cursor.execute("UPDATE tickets SET status = ?, closed_at = ?, closed_by_id = ? WHERE channel_id = ?",
                           ('closed', datetime.datetime.now(datetime.timezone.utc).isoformat(), interaction.user.id, interaction.channel.id))
            db.commit()
            
            await interaction.followup.send(f"Bilet {interaction.user.mention} tarafından kapatıldı. Akademide Başarılar :)")

        except Exception as e:
            print(f"Bilet kapatılırken hata: {e}")
            await interaction.followup.send("Bilet kapatılırken bir hata oluştu.", ephemeral=True)
        finally:
            db.close()


class ApplicationView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="📝 Yetkili Başvurusu Yap", style=ButtonStyle.success, custom_id="staff_application_button_v2")
    async def apply_button_callback(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer(ephemeral=True)
        bot_cog = interaction.client.get_cog("BasvuruSistemiCog")
        if not bot_cog: return await interaction.followup.send("❌ Sistemde bir hata oluştu (Cog bulunamadı).", ephemeral=True)
        
        settings = bot_cog.get_settings(interaction.guild.id)
        if not settings: return await interaction.followup.send("❌ Başvuru sistemi bu sunucuda ayarlanmamış.", ephemeral=True)
        
        if not settings.get("applications_open", False):
            await interaction.followup.send("❌ Yetkili alımları şu anda kapalıdır.", ephemeral=True)
            return

        active_category = interaction.guild.get_channel(settings["active_category_id"])
        staff_role = interaction.guild.get_role(settings["staff_role_id"])
        if not active_category or not staff_role: return await interaction.followup.send("❌ Ayarlanmış kategori veya rol bulunamadı.", ephemeral=True)
        
        db, cursor = bot_cog.get_db_connection()
        try:
            cursor.execute("INSERT INTO tickets (guild_id, owner_id, opened_at, status) VALUES (?, ?, ?, ?)",
                           (interaction.guild.id, interaction.user.id, datetime.datetime.now(datetime.timezone.utc).isoformat(), 'open'))
            ticket_id = cursor.lastrowid
            db.commit()
        finally:
            db.close()

        channel_name = f"başvuru-{interaction.user.name}-{ticket_id}"
        overwrites = {
            interaction.guild.default_role: PermissionOverwrite(read_messages=False),
            interaction.user: PermissionOverwrite(read_messages=True, send_messages=True),
            staff_role: PermissionOverwrite(read_messages=True, send_messages=True),
            interaction.guild.me: PermissionOverwrite(read_messages=True, send_messages=True)
        }
        try:
            new_channel = await interaction.guild.create_text_channel(name=channel_name, category=active_category, overwrites=overwrites)
        except discord.Forbidden:
            return await interaction.followup.send("❌ Kanal oluşturma yetkim yok.", ephemeral=True)
        
        db, cursor = bot_cog.get_db_connection()
        try:
            cursor.execute("UPDATE tickets SET channel_id = ? WHERE ticket_id = ?", (new_channel.id, ticket_id))
            db.commit()
        finally:
            db.close()

        welcome_embed = discord.Embed(title=f"👋 {interaction.user.display_name}, Başvuru Kanalına Hoş Geldin!", color=discord.Color.green())
        welcome_embed.description = f"Bu özel kanal, yetkili başvurunu gerçekleştirmek için oluşturuldu. Lütfen aşağıdaki soruları **tek bir mesajda, numaralandırarak** ve **detaylı** bir şekilde yanıtla.\n\nCevaplarını gönderdikten sonra {staff_role.mention} rolündeki yetkililerimiz en kısa sürede seninle ilgilenecektir."
        welcome_embed.add_field(name="📝 Başvuru Soruları", value="1. Adınız ve yaşınız nedir?\n2. Günde ortalama kaç saat aktif olabilirsiniz?\n3. Daha önceki sunucu tecrübeleriniz nelerdir?\n4. Neden LuckMC ekibinde yer almak istiyorsunuz?\n5. Kendinizle ilgili eklemek istediğiniz bir şey var mı?", inline=False)
        welcome_embed.set_footer(text="LuckMC.net | Kurallara uymak herkesin sorumluluğundadır.")
        
        await new_channel.send(content=interaction.user.mention, embed=welcome_embed, view=TicketControlView())
        
        
        dm_sent = False
        try:
            dm_embed = discord.Embed(
                title="📝 Başvuru Kanalın Oluşturuldu",
                description=f"Merhaba {interaction.user.name}, yetkili başvurusu için sana özel bir kanal oluşturuldu.",
                color=discord.Color.green(),
                timestamp=datetime.datetime.now(datetime.timezone.utc)
            )
            dm_embed.add_field(name="Oluşturulan Kanal", value=new_channel.mention, inline=False)
            dm_embed.add_field(name="Kanal ID", value=f"`{new_channel.id}`", inline=False)
            dm_embed.set_footer(text="Bu kanalda yetkililerle iletişime geçebilirsin.")
            
            await interaction.user.send(embed=dm_embed)
            dm_sent = True
        except discord.Forbidden:
            
            pass

        if dm_sent:
            await interaction.followup.send(f"✅ Başvuru kanalın oluşturuldu: {new_channel.mention}. Detaylar için özel mesajlarını kontrol et!", ephemeral=True)
        else:
            await interaction.followup.send(f"✅ Başvuru kanalın oluşturuldu: {new_channel.mention}. (Sana özel mesaj gönderemedim, DM'lerin kapalı olabilir.)", ephemeral=True)
        


class BasvuruSistemiCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._setup_database()
        self.cleanup_closed_tickets.start()

    def get_db_connection(self):
        db = sqlite3.connect("luckmc_bot.db")
        db.row_factory = sqlite3.Row
        return db, db.cursor()

    def _setup_database(self):
        db, cursor = self.get_db_connection()
        cursor.execute("CREATE TABLE IF NOT EXISTS ticket_settings (guild_id INTEGER PRIMARY KEY, active_category_id INTEGER, closed_category_id INTEGER, staff_role_id INTEGER, applications_open BOOLEAN)")
        cursor.execute("CREATE TABLE IF NOT EXISTS tickets (ticket_id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER, channel_id INTEGER UNIQUE, owner_id INTEGER, opened_at TEXT, status TEXT, closed_at TEXT, closed_by_id INTEGER)")
        db.commit()
        db.close()

    def get_settings(self, guild_id: int, custom_cursor=None):
        db, cursor = (None, custom_cursor) if custom_cursor else self.get_db_connection()
        cursor.execute("SELECT * FROM ticket_settings WHERE guild_id = ?", (guild_id,))
        res = cursor.fetchone()
        if not custom_cursor: db.close()
        return dict(res) if res else None

    def cog_unload(self):
        self.cleanup_closed_tickets.cancel()

    @tasks.loop(hours=24)
    async def cleanup_closed_tickets(self):
        thirty_days_ago = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=30)).isoformat()
        db, cursor = self.get_db_connection()
        cursor.execute("SELECT guild_id, channel_id FROM tickets WHERE status = 'closed' AND closed_at < ?", (thirty_days_ago,))
        tickets_to_delete = cursor.fetchall()
        
        for row in tickets_to_delete:
            guild_id, channel_id = row['guild_id'], row['channel_id']
            guild = self.bot.get_guild(guild_id)
            if guild:
                channel = guild.get_channel(channel_id)
                if channel:
                    try:
                        await channel.delete(reason="Bilet 30 günden eski olduğu için otomatik silindi.")
                        cursor.execute("DELETE FROM tickets WHERE channel_id = ?", (channel_id,))
                        db.commit()
                        print(f"Eski bilet kanalı silindi: {channel_id}")
                    except discord.Forbidden:
                        print(f"Hata: {channel_id} ID'li kanalı silme izni yok.")
        db.close()

    @cleanup_closed_tickets.before_loop
    async def before_cleanup(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="setupbaşvuru", description="Yeni Bilet Sistemi'ni kurar.")
    @app_commands.default_permissions(manage_guild=True)
    async def setup_application(self, interaction: discord.Interaction, aktif_kategori: CategoryChannel, kapalı_kategori: CategoryChannel, yetkili_rolü: Role):
        await interaction.response.defer(ephemeral=True)
        db, cursor = self.get_db_connection()
        cursor.execute("INSERT OR REPLACE INTO ticket_settings (guild_id, active_category_id, closed_category_id, staff_role_id, applications_open) VALUES (?, ?, ?, ?, ?)",
                       (interaction.guild.id, aktif_kategori.id, kapalı_kategori.id, yetkili_rolü.id, False))
        db.commit()
        db.close()
        
        panel_embed = discord.Embed(title="💼 LuckMC Yetkili Başvuruları", color=discord.Color.green())
        panel_embed.description = "Ekibimizin bir parçası olmak ve sunucumuzun gelişimine katkıda bulunmak için aşağıdaki butonu kullanarak başvuruda bulunabilirsiniz."
        panel_embed.set_footer(text="LuckMC.net | Kurallara uymak herkesin sorumluluğundadır.")

        await interaction.channel.send(embed=panel_embed, view=ApplicationView())
        await interaction.followup.send(f"✅ Başvuru paneli kuruldu. Alımlar kapalıdır. Açmak için `/yetkili-alım-aç` komutunu kullanın.", ephemeral=True)

    @app_commands.command(name="yetkili-alım-aç", description="Yetkili başvurularını aktif hale getirir.")
    @app_commands.default_permissions(manage_guild=True)
    async def open_applications(self, interaction: discord.Interaction):
        db, cursor = self.get_db_connection()
        cursor.execute("UPDATE ticket_settings SET applications_open = ? WHERE guild_id = ?", (True, interaction.guild.id))
        db.commit()
        db.close()
        await interaction.response.send_message("✅ Yetkili alımları **açıldı**.", ephemeral=True)

    @app_commands.command(name="yetkili-alım-kapat", description="Yetkili başvurularını devre dışı bırakır.")
    @app_commands.default_permissions(manage_guild=True)
    async def close_applications(self, interaction: discord.Interaction):
        db, cursor = self.get_db_connection()
        cursor.execute("UPDATE ticket_settings SET applications_open = ? WHERE guild_id = ?", (False, interaction.guild.id))
        db.commit()
        db.close()
        await interaction.response.send_message("✅ Yetkili alımları **kapatıldı**.", ephemeral=True)


async def setup(bot: commands.Bot):
    bot.add_view(ApplicationView())
    bot.add_view(TicketControlView())
    await bot.add_cog(BasvuruSistemiCog(bot))