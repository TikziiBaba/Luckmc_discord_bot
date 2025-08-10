import discord
import os
import asyncio
from discord.ext import commands
from dotenv import load_dotenv
from discord import app_commands
from typing import List, Optional
import sqlite3


def setup_database():
    """Veritabanını ve gerekli tabloları oluşturur."""
    db = sqlite3.connect("luckmc_bot.db")
    cursor = db.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS blacklist (
            user_id INTEGER PRIMARY KEY,
            reason TEXT
        )
    ''')
    db.commit()
    db.close()
    print("Veritabanı kurulumu kontrol edildi ve hazır.")

class BlacklistedUser(commands.CheckFailure):
    """Kullanıcı karalistede olduğunda fırlatılacak özel hata."""
    pass


load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.presences = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)




@bot.check
async def block_blacklisted_prefix(ctx: commands.Context):
    if await bot.is_owner(ctx.author):
        return True
        
    db = sqlite3.connect("luckmc_bot.db")
    cursor = db.cursor()
    cursor.execute("SELECT user_id FROM blacklist WHERE user_id = ?", (ctx.author.id,))
    result = cursor.fetchone()
    db.close()
    
    if result:
        raise BlacklistedUser("Kullanıcı karalistede.")
    return True


async def block_blacklisted_slash(interaction: discord.Interaction) -> bool:
    
    if await bot.is_owner(interaction.user):
        return True
    
   
    db = sqlite3.connect("luckmc_bot.db")
    cursor = db.cursor()
    cursor.execute("SELECT user_id FROM blacklist WHERE user_id = ?", (interaction.user.id,))
    result = cursor.fetchone()
    db.close()

    if result:
        
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message("Şu anda size hizmet veremiyorum.", ephemeral=True)
        except discord.errors.InteractionResponded:
           
            pass
        return False 
    
    return True 


async def handle_blacklist_error(interaction_or_context, error):
    actual_error = getattr(error, 'original', error)
    if isinstance(actual_error, BlacklistedUser):
        error_message = "Şu anda size hizmet veremiyorum."
        try:
            
            if isinstance(interaction_or_context, commands.Context):
                await interaction_or_context.send(error_message, delete_after=5)
        except discord.HTTPException:
            pass
        return True
    return False

@bot.event
async def on_command_error(ctx: commands.Context, error):
    if await handle_blacklist_error(ctx, error):
        return
    
    print(f"Bir prefix komutunda işlenmeyen hata: {error}")

@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    
    print(f"Bir slash komutunda işlenmeyen hata: {error}")


@bot.event
async def on_ready():
    """Bot Discord'a başarıyla bağlandığında çalışır."""
    print(f'{bot.user.name} olarak Discord\'a bağlandım!')
    print(f'Bot ID: {bot.user.id}')
    
    
    bot.tree.interaction_check = block_blacklisted_slash
    
    activity = discord.Game(name="oyna.luckmc.net")
    await bot.change_presence(status=discord.Status.online, activity=activity)
    print(f'Aktivite "{activity.name}" olarak ayarlandı.')
    print('-----------------------------------------')
    print('Bot komutları kullanmaya hazır!')



async def load_cogs():
    """'cogs' klasöründeki tüm uzantıları (cog'ları) yükler."""
    print('-----------------------------------------')
    cogs_path = './cogs'
    if not os.path.exists(cogs_path):
        os.makedirs(cogs_path)
        print(f"'{cogs_path}' klasörü oluşturuldu.")

    for filename in os.listdir(cogs_path):
        if filename.endswith('.py'):
            try:
                await bot.load_extension(f'cogs.{filename[:-3]}')
                print(f'[COG] {filename} başarıyla yüklendi.')
            except Exception as e:
                print(f'[HATA] {filename} yüklenirken bir sorun oluştu: {e}')
    print('-----------------------------------------')



@bot.command(name='sync')
@commands.guild_only()
@commands.is_owner()
async def sync(ctx: commands.Context, guilds: commands.Greedy[discord.Object], spec: Optional[str] = None):
    
    if not guilds:
        if spec == "~": synced = await ctx.bot.tree.sync(guild=ctx.guild)
        elif spec == "*":
            ctx.bot.tree.copy_global_to(guild=ctx.guild)
            synced = await ctx.bot.tree.sync(guild=ctx.guild)
        elif spec == "^":
            ctx.bot.tree.clear_commands(guild=ctx.guild)
            await ctx.bot.tree.sync(guild=ctx.guild)
            synced = []
        else: synced = await ctx.bot.tree.sync()
        await ctx.send(f"{len(synced)} komut {'bu sunucuya' if spec else 'global olarak'} senkronize edildi.")
        return
    ret = 0
    for guild in guilds:
        try: await ctx.bot.tree.sync(guild=guild)
        except discord.HTTPException: pass
        else: ret += 1
    await ctx.send(f"{ret}/{len(guilds)} sunucuya komutlar senkronize edildi.")


async def main():
    """Botu düzgün bir şekilde başlatan ana fonksiyon."""
    setup_database()
    async with bot:
        await load_cogs()
        await bot.start(TOKEN)


if __name__ == '__main__':
    if not TOKEN:
        print("HATA: .env dosyasında DISCORD_TOKEN bulunamadı. Lütfen kontrol edin.")
    else:
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            print("\nBot manuel olarak kapatılıyor.")
        except discord.errors.LoginFailure:
            print("HATA: Geçersiz bir token girildi. Lütfen .env dosyasındaki DISCORD_TOKEN'i kontrol edin.")