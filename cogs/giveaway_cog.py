import discord
from discord.ext import commands, tasks
from discord import app_commands, ui, ButtonStyle, TextChannel
import datetime
import random
import re
import sqlite3


def parse_duration(duration_str: str) -> int:
    regex = re.compile(r"(\d+)([smhd])")
    matches = regex.findall(duration_str.lower())
    if not matches:
        raise ValueError("Geçersiz süre formatı. Örnek: 1d, 12h, 30m, 10s")
    
    total_seconds = 0
    for value, unit in matches:
        value = int(value)
        if unit == 's': total_seconds += value
        elif unit == 'm': total_seconds += value * 60
        elif unit == 'h': total_seconds += value * 3600
        elif unit == 'd': total_seconds += value * 86400
    return total_seconds


class GiveawayJoinView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="Katıl", style=ButtonStyle.success, emoji="🎉", custom_id="persistent_giveaway_join_button")
    async def join_button_callback(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        cog = interaction.client.get_cog("GiveawayCog")
        if not cog:
            return await interaction.followup.send("Çekiliş sisteminde bir hata oluştu (Cog bulunamadı).", ephemeral=True)

        giveaway_id = interaction.message.id
        user_id = interaction.user.id
        
        db, cursor = cog.get_db_connection()
        try:
            cursor.execute("SELECT prize FROM giveaways WHERE message_id = ? AND is_active = 1", (giveaway_id,))
            giveaway_data = cursor.fetchone()

            if not giveaway_data:
                button.disabled = True
                await interaction.message.edit(view=self)
                await interaction.followup.send("Bu çekiliş artık aktif değil.", ephemeral=True)
                return

            try:
                cursor.execute("INSERT INTO giveaway_participants (giveaway_message_id, user_id) VALUES (?, ?)", (giveaway_id, user_id))
                db.commit()
                
                cursor.execute("SELECT COUNT(*) FROM giveaway_participants WHERE giveaway_message_id = ?", (giveaway_id,))
                participant_count = cursor.fetchone()[0]
                
                original_embed = interaction.message.embeds[0]
                original_embed.set_field_at(0, name="Katılımcı Sayısı", value=f"**{participant_count}**")
                await interaction.message.edit(embed=original_embed)
                
                await interaction.followup.send("✅ Çekilişe başarıyla katıldın!", ephemeral=True)
            except sqlite3.IntegrityError:
                await interaction.followup.send("Zaten bu çekilişe katıldın!", ephemeral=True)
        finally:
            db.close()


class GiveawayCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._setup_database()
        self.bot.add_view(GiveawayJoinView())
        self.check_giveaways_task.start()

    def get_db_connection(self):
        db = sqlite3.connect("luckmc_bot.db")
        db.row_factory = sqlite3.Row
        return db, db.cursor()

    def _setup_database(self):
        db, cursor = self.get_db_connection()
        
        cursor.execute('CREATE TABLE IF NOT EXISTS giveaways (message_id INTEGER PRIMARY KEY, guild_id INTEGER NOT NULL, channel_id INTEGER NOT NULL, prize TEXT NOT NULL, winner_count INTEGER NOT NULL, end_timestamp INTEGER NOT NULL, is_active INTEGER DEFAULT 1)')
        cursor.execute('CREATE TABLE IF NOT EXISTS giveaway_participants (giveaway_message_id INTEGER NOT NULL, user_id INTEGER NOT NULL, FOREIGN KEY(giveaway_message_id) REFERENCES giveaways(message_id), PRIMARY KEY (giveaway_message_id, user_id))')
        db.commit()
        db.close()

    def cog_unload(self):
        self.check_giveaways_task.cancel()

    async def _end_giveaway(self, giveaway_id: int):
        db, cursor = self.get_db_connection()
        try:
            cursor.execute("SELECT * FROM giveaways WHERE message_id = ?", (giveaway_id,))
            gw_data = cursor.fetchone()
            if not gw_data: return
            
            msg_id, guild_id, ch_id, prize, win_count, end_ts, is_active = gw_data
            
            cursor.execute("SELECT user_id FROM giveaway_participants WHERE giveaway_message_id = ?", (giveaway_id,))
            participants = [row['user_id'] for row in cursor.fetchall()]
            
            guild = self.bot.get_guild(guild_id)
            channel = guild.get_channel(ch_id) if guild else None
            
            if not channel:
                cursor.execute("UPDATE giveaways SET is_active = 0 WHERE message_id = ?", (giveaway_id,)); db.commit(); return

            try:
                giveaway_message = await channel.fetch_message(msg_id)
            except (discord.NotFound, discord.Forbidden):
                cursor.execute("UPDATE giveaways SET is_active = 0 WHERE message_id = ?", (giveaway_id,)); db.commit(); return
                
            winners, winner_mentions = [], "Kimse katılmadı!"
            if participants:
                num_to_win = min(win_count, len(participants))
                winner_ids = random.sample(participants, num_to_win)
                for wid in winner_ids:
                    if member := guild.get_member(wid): winners.append(member)
                if winners: winner_mentions = ", ".join(w.mention for w in winners)

            end_embed = giveaway_message.embeds[0]
            end_embed.title = f"🎉 Çekiliş Bitti: {prize} 🎉"
            end_embed.description = f"**Kazanan(lar):** {winner_mentions}"
            end_embed.color = discord.Color.red()
            end_embed.clear_fields()
            end_embed.add_field(name="Toplam Katılımcı", value=f"**{len(participants)}** kişi katıldı.")
            end_embed.set_footer(text="LuckMC.net | Çekiliş sona erdi.")
            
            await giveaway_message.edit(embed=end_embed, view=None)
            if winners: await giveaway_message.channel.send(f"Tebrikler {winner_mentions}! **{prize}** ödülünü kazandınız!")
                
            cursor.execute("UPDATE giveaways SET is_active = 0 WHERE message_id = ?", (giveaway_id,))
            db.commit()
        finally:
            db.close()

    @tasks.loop(seconds=30)
    async def check_giveaways_task(self):
        now_ts = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
        db, cursor = self.get_db_connection()
        try:
            cursor.execute("SELECT message_id FROM giveaways WHERE is_active = 1 AND end_timestamp <= ?", (now_ts,))
            finished_giveaways = cursor.fetchall()
        finally:
            db.close()
        for (row,) in finished_giveaways:
            await self._end_giveaway(row)
    
    @check_giveaways_task.before_loop
    async def before_check_giveaways(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="çekilişbaşlat", description="Yeni bir çekiliş başlatır.")
    @app_commands.default_permissions(manage_guild=True)
    async def start_giveaway(self, interaction: discord.Interaction, kanal: TextChannel, süre: str, kazanan_sayisi: int, ödül: str):
        await interaction.response.defer(ephemeral=True)
        
        try:
            duration_seconds = parse_duration(süre)
            if duration_seconds < 10: return await interaction.followup.send("❌ Süre en az 10 saniye olmalıdır.", ephemeral=True)
        except ValueError as e:
            return await interaction.followup.send(f"❌ Hata: {e}", ephemeral=True)

        end_timestamp = int((datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=duration_seconds)).timestamp())
        
        start_embed = discord.Embed(title=f"🎉 Çekiliş: {ödül} 🎉", description=f"Katılmak için aşağıdaki **Katıl** butonuna tıkla!\n\n**Kazanan Sayısı:** {kazanan_sayisi}", color=discord.Color.green())
        start_embed.add_field(name="Katılımcı Sayısı", value="**0**", inline=False)
        start_embed.add_field(name="Bitiş Zamanı", value=f"<t:{end_timestamp}:R> (<t:{end_timestamp}:F>)", inline=False)
        start_embed.set_footer(text="LuckMC.net | Bol şans!")

        try:
            giveaway_message = await kanal.send(embed=start_embed, view=GiveawayJoinView())
        except discord.Forbidden:
            return await interaction.followup.send(f"❌ Botun {kanal.mention} kanalına mesaj gönderme yetkisi yok.", ephemeral=True)

        db, cursor = self.get_db_connection()
        try:
            cursor.execute("INSERT INTO giveaways (message_id, guild_id, channel_id, prize, winner_count, end_timestamp, is_active) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (giveaway_message.id, interaction.guild_id, kanal.id, ödül, kazanan_sayisi, end_timestamp, 1))
            db.commit()
        finally:
            db.close()

        await interaction.followup.send(f"✅ Çekiliş başarıyla {kanal.mention} kanalında başlatıldı!", ephemeral=True)

async def setup(bot: commands.Bot):
    await bot.add_cog(GiveawayCog(bot))