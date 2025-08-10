import discord
from discord.ext import commands, tasks
from discord import app_commands, ui, ButtonStyle, TextChannel, Role, CategoryChannel, PermissionOverwrite
import datetime
import sqlite3
import asyncio


class DestekTicketControlView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="Bileti Kapat", style=ButtonStyle.danger, custom_id="close_destek_ticket_button")
    async def close_ticket(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer()
        bot_cog = interaction.client.get_cog("DestekSistemiCog")
        if not bot_cog:
            return await interaction.followup.send("❌ Sistemde bir hata oluştu (Cog bulunamadı).")

        db, cursor = bot_cog.get_db_connection()
        try:
            settings = bot_cog.get_settings(interaction.guild.id, cursor)
            if not settings or not settings.get("closed_category_id"):
                await interaction.followup.send("❌ Kapatılmış bilet kategorisi ayarlanmamış.", ephemeral=True)
                return
                
            closed_category = interaction.guild.get_channel(settings["closed_category_id"])
            if not closed_category:
                await interaction.followup.send("❌ Kapatılmış bilet kategorisi bulunamadı.", ephemeral=True)
                return

            cursor.execute("SELECT owner_id, ticket_id FROM tickets WHERE channel_id = ?", (interaction.channel.id,))
            ticket_data = cursor.fetchone()
            if not ticket_data: return

            owner_id, ticket_id = ticket_data['owner_id'], ticket_data['ticket_id']
            owner = interaction.guild.get_member(owner_id)
            owner_name = owner.name if owner else f"ayrilan-uye-{owner_id}"
            new_name = f"kapandı-destek-{owner_name}-{ticket_id}"
            
            staff_role_id = settings.get("staff_role_id")
            staff_role = interaction.guild.get_role(staff_role_id) if staff_role_id else None

            overwrites = interaction.channel.overwrites
            overwrites[interaction.guild.default_role] = PermissionOverwrite(read_messages=False)
            overwrites[interaction.guild.me] = PermissionOverwrite(read_messages=True)
            if staff_role:
                overwrites[staff_role] = PermissionOverwrite(read_messages=True, send_messages=False)
            if owner:
                overwrites[owner] = PermissionOverwrite(read_messages=False)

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
            
            await interaction.followup.send(f"Bilet {interaction.user.mention} tarafından kapatıldı. Umarım Sorunlarınız Çözülmüştür")

        except Exception as e:
            print(f"Destek bileti kapatılırken hata: {e}")
            await interaction.followup.send("Bilet kapatılırken bir hata oluştu.", ephemeral=True)
        finally:
            db.close()


class DestekView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="📨 Destek Talebi Oluştur", style=ButtonStyle.primary, custom_id="destek_ticket_button")
    async def apply_button_callback(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer(ephemeral=True)
        bot_cog = interaction.client.get_cog("DestekSistemiCog")
        if not bot_cog: return await interaction.followup.send("❌ Sistemde bir hata oluştu (Cog bulunamadı).", ephemeral=True)
        
        settings = bot_cog.get_settings(interaction.guild.id)
        if not settings: return await interaction.followup.send("❌ Destek sistemi bu sunucuda ayarlanmamış.", ephemeral=True)
        
        if not settings.get("tickets_open", False):
            return await interaction.followup.send("❌ Destek talepleri şu anda kapalıdır.", ephemeral=True)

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

        channel_name = f"destek-{interaction.user.name}-{ticket_id}"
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

        welcome_embed = discord.Embed(title=f"👋 {interaction.user.display_name}, Destek Kanalına Hoş Geldin!", color=discord.Color.blue())
        welcome_embed.description = f"Bu özel kanal, destek talebini yetkililere iletmek için oluşturuldu. Lütfen yaşadığın sorunu veya talebini **detaylı** bir şekilde açıkla.\n\nYetkililerimiz en kısa sürede seninle ilgilenecektir."
        welcome_embed.set_footer(text="LuckMC.net | Lütfen sabırla bekleyiniz.")
        
        await new_channel.send(content=f"Hoş geldin {interaction.user.mention}! {staff_role.mention} rolündeki yetkililerimiz yakında burada olacak.", embed=welcome_embed, view=DestekTicketControlView())
        
        dm_sent = False
        try:
            dm_embed = discord.Embed(
                title="📨 Destek Talebin Oluşturuldu",
                description=f"Merhaba {interaction.user.name}, destek talebin için sana özel bir kanal oluşturuldu.",
                color=discord.Color.blue(),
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
            await interaction.followup.send(f"✅ Destek talebin için özel bir kanal oluşturuldu: {new_channel.mention}. Detaylar için özel mesajlarını kontrol et!", ephemeral=True)
        else:
            await interaction.followup.send(f"✅ Destek talebin için özel bir kanal oluşturuldu: {new_channel.mention}. (Sana özel mesaj gönderemedim, DM'lerin kapalı olabilir.)", ephemeral=True)



class DestekSistemiCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._setup_destek_database()
        

    def get_db_connection(self):
        db = sqlite3.connect("luckmc_bot.db")
        db.row_factory = sqlite3.Row
        return db, db.cursor()

    def _setup_destek_database(self):
        db, cursor = self.get_db_connection()
        cursor.execute("CREATE TABLE IF NOT EXISTS destek_settings (guild_id INTEGER PRIMARY KEY, active_category_id INTEGER, closed_category_id INTEGER, staff_role_id INTEGER, tickets_open BOOLEAN)")
        db.commit()
        db.close()

    def get_settings(self, guild_id: int, custom_cursor=None):
        db, cursor = (None, custom_cursor) if custom_cursor else self.get_db_connection()
        cursor.execute("SELECT * FROM destek_settings WHERE guild_id = ?", (guild_id,))
        res = cursor.fetchone()
        if not custom_cursor: db.close()
        return dict(res) if res else None

   
    @app_commands.command(name="setupdestek", description="Yeni Destek Bilet Sistemi'ni kurar.")
    @app_commands.default_permissions(manage_guild=True)
    async def setup_destek(self, interaction: discord.Interaction, aktif_kategori: CategoryChannel, kapalı_kategori: CategoryChannel, yetkili_rolü: Role):
        await interaction.response.defer(ephemeral=True)
        db, cursor = self.get_db_connection()
        cursor.execute("INSERT OR REPLACE INTO destek_settings (guild_id, active_category_id, closed_category_id, staff_role_id, tickets_open) VALUES (?, ?, ?, ?, ?)",
                       (interaction.guild.id, aktif_kategori.id, kapalı_kategori.id, yetkili_rolü.id, False))
        db.commit()
        db.close()
        
        panel_embed = discord.Embed(title="📨 LuckMC Destek Sistemi", color=discord.Color.blue())
        panel_embed.description = "Bir sorun mu yaşıyorsun veya bir yetkiliye ulaşmak mı istiyorsun?\n\nAşağıdaki butonu kullanarak doğrudan yetkili ekibimizle iletişime geçmek için bir bilet oluşturabilirsin."
        panel_embed.set_footer(text="LuckMC.net | Lütfen sadece gerekli durumlarda bilet oluşturun.")

        await interaction.channel.send(embed=panel_embed, view=DestekView())
        await interaction.followup.send(f"✅ Destek paneli kuruldu. Talepler şu anda **kapalıdır**. Açmak için `/destek-aç` komutunu kullanın.", ephemeral=True)

    @app_commands.command(name="destek-aç", description="Destek taleplerini aktif hale getirir.")
    @app_commands.default_permissions(manage_guild=True)
    async def open_destek(self, interaction: discord.Interaction):
        db, cursor = self.get_db_connection()
        cursor.execute("UPDATE destek_settings SET tickets_open = ? WHERE guild_id = ?", (True, interaction.guild.id))
        db.commit()
        db.close()
        await interaction.response.send_message("✅ Destek talepleri **açıldı**.", ephemeral=True)

    @app_commands.command(name="destek-kapat", description="Destek taleplerini devre dışı bırakır.")
    @app_commands.default_permissions(manage_guild=True)
    async def close_destek(self, interaction: discord.Interaction):
        db, cursor = self.get_db_connection()
        cursor.execute("UPDATE destek_settings SET tickets_open = ? WHERE guild_id = ?", (False, interaction.guild.id))
        db.commit()
        db.close()
        await interaction.response.send_message("✅ Destek talepleri **kapatıldı**.", ephemeral=True)


async def setup(bot: commands.Bot):
    bot.add_view(DestekView())
    bot.add_view(DestekTicketControlView())
    await bot.add_cog(DestekSistemiCog(bot))