

import discord
from discord.ext import commands
import sqlite3
import datetime

class BlacklistCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.group(name="darklist", invoke_without_command=True)
    @commands.is_owner()
    async def darklist(self, ctx: commands.Context):
        await ctx.send("Lütfen bir alt komut belirtin: `add`, `remove`, `check`")

    @darklist.command(name="add")
    @commands.is_owner()
    async def add_to_blacklist(self, ctx: commands.Context, user: discord.User, *, reason: str = "Belirtilmedi"):
        db = sqlite3.connect("luckmc_bot.db")
        cursor = db.cursor()
        try:
            timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
            cursor.execute(
                "INSERT INTO blacklist (user_id, reason, moderator_id, timestamp) VALUES (?, ?, ?, ?)",
                (user.id, reason, ctx.author.id, timestamp)
            )
            db.commit()
            await ctx.send(f"✅ **{user.name}** (`{user.id}`) karalisteye eklendi. Sebep: {reason}")
        except sqlite3.IntegrityError:
            await ctx.send(f"⚠️ Bu kullanıcı zaten karalistede.")
        finally:
            db.close()

    @darklist.command(name="remove")
    @commands.is_owner()
    async def remove_from_blacklist(self, ctx: commands.Context, user: discord.User):
        db = sqlite3.connect("luckmc_bot.db")
        cursor = db.cursor()
        cursor.execute("DELETE FROM blacklist WHERE user_id = ?", (user.id,))
        
        if cursor.rowcount > 0:
            db.commit()
            await ctx.send(f"✅ **{user.name}** (`{user.id}`) karalisteden kaldırıldı.")
        else:
            await ctx.send("⚠️ Bu kullanıcı karalistede bulunamadı.")
        db.close()

    @darklist.command(name="check")
    @commands.is_owner()
    async def check_blacklist(self, ctx: commands.Context, user: discord.User):
        db = sqlite3.connect("luckmc_bot.db")
        cursor = db.cursor()
        cursor.execute("SELECT reason, moderator_id, timestamp FROM blacklist WHERE user_id = ?", (user.id,))
        result = cursor.fetchone()
        db.close()

        if result:
            reason, mod_id, ts = result
            moderator = self.bot.get_user(mod_id) or f"Bilinmeyen (ID: {mod_id})"
            timestamp_dt = datetime.datetime.fromisoformat(ts)
            await ctx.send(f"🚨 **{user.name}** karalistede.\n**Sebep:** {reason}\n**Ekleyen:** {moderator}\n**Tarih:** <t:{int(timestamp_dt.timestamp())}:F>")
        else:
            await ctx.send(f"✅ **{user.name}** karalistede değil.")


async def setup(bot: commands.Bot):
    await bot.add_cog(BlacklistCog(bot))