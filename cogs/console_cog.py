# cogs/console_cog.py
import discord
from discord.ext import commands, tasks
import sqlite3
import datetime

class ConsoleCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.check_for_commands.start()

    def cog_unload(self):
        self.check_for_commands.cancel()

    def get_db_connection(self):
        
        db = sqlite3.connect("luckmc_bot.db")
        db.row_factory = sqlite3.Row
        return db

    @tasks.loop(seconds=3.0) 
    async def check_for_commands(self):
        await self.bot.wait_until_ready()
        
        db = self.get_db_connection()
        cursor = db.cursor()
        
        
        cursor.execute("SELECT * FROM web_commands WHERE is_executed = 0")
        commands_to_run = cursor.fetchall()

        for cmd_row in commands_to_run:
            command_id = cmd_row['id']
            command_str = cmd_row['command_str']
            
            
            response_text = await self.process_console_command(command_str)
            
           
            cursor.execute(
                "UPDATE web_commands SET is_executed = 1, response = ? WHERE id = ?",
                (response_text, command_id)
            )
            db.commit()
            print(f"[KONSOL] '{command_str}' komutu işlendi. Yanıt: {response_text}")

        db.close()

    async def process_console_command(self, command_string: str) -> str:
        """Gelen komut metnini işler ve bir yanıt döndürür."""
        parts = command_string.strip().lower().split()
        if not parts:
            return "Boş komut."

        cmd = parts[0]
        args = parts[1:]

        
        if cmd == "reload":
            if not args:
                return "Hata: Lütfen yeniden yüklenecek cog'un adını belirtin (örn: reload general_cog)."
            
            cog_name = args[0]
            try:
               
                await self.bot.reload_extension(f"cogs.{cog_name}")
                return f"✅ '{cog_name}' adlı cog başarıyla yeniden yüklendi."
            except commands.ExtensionNotLoaded:
                return f"❌ Hata: '{cog_name}' adlı cog daha önce yüklenmemiş."
            except commands.ExtensionNotFound:
                return f"❌ Hata: '{cog_name}' adında bir cog dosyası bulunamadı."
            except Exception as e:
                return f"❌ '{cog_name}' yüklenirken bir hata oluştu: {e}"
        
        
        elif cmd == "ping":
            return f"Pong! Bot gecikmesi: {round(self.bot.latency * 1000)}ms"

        return f"Hata: Bilinmeyen komut '{cmd}'."

async def setup(bot: commands.Bot):
    await bot.add_cog(ConsoleCog(bot))