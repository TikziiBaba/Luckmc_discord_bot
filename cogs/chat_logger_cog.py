# cogs/chat_logger_cog.py
import discord
from discord.ext import commands
from discord import app_commands, TextChannel
import sqlite3
import datetime
from utils.config_manager import load_chat_log_config, save_chat_log_config

class ChatLoggerCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="sohbetlog-ayarla", description="Mesajların loglanacağı kanalı ayarlar.")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_chat_log(self, interaction: discord.Interaction, kanal: TextChannel):
        config = load_chat_log_config()
        config[str(interaction.guild.id)] = {"channel_id": kanal.id}
        save_chat_log_config(config)
        await interaction.response.send_message(f"✅ Sohbet log kanalı {kanal.mention} olarak ayarlandı.", ephemeral=True)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        config = load_chat_log_config()
        guild_config = config.get(str(message.guild.id))
        if not guild_config or message.channel.id != guild_config["channel_id"]:
            return

        
        db = sqlite3.connect("luckmc_bot.db")
        db.execute(
            "INSERT INTO chat_logs (guild_id, channel_id, user_id, username, message_content, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
            (message.guild.id, message.channel.id, message.author.id, message.author.name, message.content, datetime.datetime.now(datetime.timezone.utc).isoformat())
        )
        db.commit()
        db.close()

async def setup(bot):
    await bot.add_cog(ChatLoggerCog(bot))