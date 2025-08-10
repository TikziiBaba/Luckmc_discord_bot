import discord
from discord.ext import commands
import sqlite3
import datetime
import random

class EkonomiPrefixCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = sqlite3.connect('luckmc_bot.db')
        self.cursor = self.db.cursor()
        self._setup_database()
        self.message_counts = {}

    def _setup_database(self):
        """Ekonomi, market ve envanter için gerekli tabloları oluşturur."""
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS economy (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                balance INTEGER DEFAULT 0,
                PRIMARY KEY (guild_id, user_id)
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS item_market (
                guild_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                price INTEGER NOT NULL,
                description TEXT,
                PRIMARY KEY (guild_id, item_name)
            )
        ''')
       
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_inventory (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                quantity INTEGER DEFAULT 1,
                PRIMARY KEY (guild_id, user_id, item_name)
            )
        ''')
        self.db.commit()

    
    def get_balance(self, guild_id: int, user_id: int) -> int:
        self.cursor.execute("SELECT balance FROM economy WHERE guild_id = ? AND user_id = ?", (guild_id, user_id))
        result = self.cursor.fetchone()
        if result is None:
            self.cursor.execute("INSERT OR IGNORE INTO economy (guild_id, user_id, balance) VALUES (?, ?, ?)", (guild_id, user_id, 0))
            self.db.commit()
            return 0
        return result[0]
    def update_balance(self, guild_id: int, user_id: int, amount: int):
        current_balance = self.get_balance(guild_id, user_id)
        new_balance = current_balance + amount
        self.cursor.execute("UPDATE economy SET balance = ? WHERE guild_id = ? AND user_id = ?", (new_balance, guild_id, user_id))
        self.db.commit()
        return new_balance

    
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild: return
        guild_id = message.guild.id; user_id = message.author.id
        if guild_id not in self.message_counts: self.message_counts[guild_id] = {}
        if user_id not in self.message_counts[guild_id]: self.message_counts[guild_id][user_id] = 0
        self.message_counts[guild_id][user_id] += 1
        if self.message_counts[guild_id][user_id] >= 60:
            self.message_counts[guild_id][user_id] = 0
            self.update_balance(guild_id, user_id, 1)
            print(f"EKONOMİ: {message.author.name}, 60 mesaja ulaştığı için 1 LuckCoin kazandı.")
            
   
    @commands.command(name="bakiye", aliases=['luckcoin', 'param'])
    async def bakiye(self, ctx: commands.Context, üye: discord.Member = None):
        target_user = üye or ctx.author
        balance = self.get_balance(ctx.guild.id, target_user.id)
        embed = discord.Embed(title=f"💰 {target_user.display_name} Bakiye Bilgisi", color=discord.Color.gold())
        embed.set_thumbnail(url=target_user.display_avatar.url)
        embed.add_field(name="LuckCoin", value=f"**{balance:,}** LC")
        await ctx.send(embed=embed)

    
    @commands.command(name="envanter", aliases=['eşyalarım'])
    async def envanter(self, ctx: commands.Context, üye: discord.Member = None):
        """Envanterinizdeki eşyaları gösterir."""
        target_user = üye or ctx.author
        
        self.cursor.execute("SELECT item_name, quantity FROM user_inventory WHERE guild_id = ? AND user_id = ?", (ctx.guild.id, target_user.id))
        items = self.cursor.fetchall()

        embed = discord.Embed(title=f"🎒 {target_user.display_name} Envanteri", color=discord.Color.orange())
        
        if not items:
            embed.description = "Envanterin boş görünüyor. `!market` komutuyla yeni eşyalar satın alabilirsin."
        else:
            description = ""
            for item in items:
                description += f"- **{item[0]}** (x{item[1]})\n"
            embed.description = description
            
        await ctx.send(embed=embed)

   
    @commands.command(name="market")
    async def market(self, ctx: commands.Context):
        """Markette satılan eşyaları ve fiyatlarını gösterir."""
        self.cursor.execute("SELECT item_name, price, description FROM item_market WHERE guild_id = ?", (ctx.guild.id,))
        items = self.cursor.fetchall()

        embed = discord.Embed(title="🛒 LuckCoin Eşya Marketi", color=discord.Color.purple())
        
        if not items:
            embed.description = "Markette şu anda satılık bir eşya bulunmuyor. Yöneticiler `!market-ekle` komutuyla ekleyebilir."
        else:
            description = "Aşağıdaki eşyaları `!satınal <eşya_adı>` komutuyla satın alabilirsiniz.\n\n"
            for item in items:
                
                description += f"**{item[0]}** - `{item[1]:,} LC`\n"
                if item[2]: 
                    description += f"  *└ {item[2]}*\n"
            embed.description = description
            
        embed.set_footer(text=f"Bakiyenizi öğrenmek için: !bakiye")
        await ctx.send(embed=embed)

    @commands.command(name="satınal")
    async def satinal(self, ctx: commands.Context, *, eşya_adı: str):
        """Marketten bir eşya satın alır."""
        
        self.cursor.execute("SELECT price, description FROM item_market WHERE guild_id = ? AND lower(item_name) = ?", (ctx.guild.id, eşya_adı.lower()))
        item = self.cursor.fetchone()

        if not item:
            return await ctx.send(f"❌ **{eşya_adı}** adında bir eşya markette bulunamadı.")
            
        price = item[0]

        
        user_balance = self.get_balance(ctx.guild.id, ctx.author.id)
        if user_balance < price:
            return await ctx.send(f"❌ Yeterli LuckCoin'in yok! Bu eşya için **{price:,} LC** gerekiyor, sende ise **{user_balance:,} LC** var.")

        
        self.update_balance(ctx.guild.id, ctx.author.id, -price)
        
       
        self.cursor.execute("INSERT INTO user_inventory (guild_id, user_id, item_name, quantity) VALUES (?, ?, ?, 1) ON CONFLICT(guild_id, user_id, item_name) DO UPDATE SET quantity = quantity + 1",
                            (ctx.guild.id, ctx.author.id, eşya_adı))
        self.db.commit()
        
        await ctx.send(f"🎉 Tebrikler! **1 adet {eşya_adı}** satın aldın. Hesabından **{price:,} LuckCoin** düşüldü.")

   
    @commands.group(name="market-yönet", invoke_without_command=True)
    @commands.has_permissions(manage_guild=True)
    async def market_yonet(self, ctx: commands.Context):
        await ctx.send("Lütfen bir alt komut belirtin: `ekle` veya `sil`.")

    @market_yonet.command(name="ekle")
    @commands.has_permissions(manage_guild=True)
    async def market_ekle(self, ctx: commands.Context, fiyat: int, *, ad_ve_aciklama: str):
        """Markete satılık bir eşya ekler. Örnek: !market-yönet ekle 1000 Şans İksiri - Şansını %10 artırır."""
        if fiyat <= 0:
            return await ctx.send("❌ Fiyat 0'dan büyük olmalı.")
        
        
        parts = ad_ve_aciklama.split(' - ', 1)
        item_name = parts[0].strip()
        description = parts[1].strip() if len(parts) > 1 else None

        self.cursor.execute("INSERT OR REPLACE INTO item_market (guild_id, item_name, price, description) VALUES (?, ?, ?, ?)",
                            (ctx.guild.id, item_name, fiyat, description))
        self.db.commit()
        await ctx.send(f"✅ **{item_name}** adlı eşya, **{fiyat:,} LuckCoin** fiyatıyla markete eklendi.")

    @market_yonet.command(name="sil")
    @commands.has_permissions(manage_guild=True)
    async def market_sil(self, ctx: commands.Context, *, eşya_adı: str):
        """Marketten bir eşyayı kaldırır."""
        self.cursor.execute("DELETE FROM item_market WHERE guild_id = ? AND lower(item_name) = ?", (ctx.guild.id, eşya_adı.lower()))
        self.db.commit()
        if self.cursor.rowcount > 0:
            await ctx.send(f"✅ **{eşya_adı}** adlı eşya marketten kaldırıldı.")
        else:
            await ctx.send("❌ Bu isimde bir eşya markette bulunamadı.")

    
    @commands.command(name="luckcoin-ekle")
    @commands.has_permissions(manage_guild=True)
    async def ekle(self, ctx: commands.Context, üye: discord.Member, miktar: int): await ctx.send(f"✅ {üye.mention} kullanıcısına **{miktar:,} LuckCoin** eklendi. Yeni bakiye: **{self.update_balance(ctx.guild.id, üye.id, miktar):,} LC**")
    @commands.command(name="luckcoin-sil")
    @commands.has_permissions(manage_guild=True)
    async def sil(self, ctx: commands.Context, üye: discord.Member, miktar: int):
        if miktar > self.get_balance(ctx.guild.id, üye.id): return await ctx.send(f"❌ Kullanıcının bakiyesinden daha fazla LuckCoin silemezsiniz.")
        await ctx.send(f"✅ {üye.mention} kullanıcısından **{miktar:,} LuckCoin** silindi. Yeni bakiye: **{self.update_balance(ctx.guild.id, üye.id, -miktar):,} LC**")
    @commands.command(name="luckcoin-ayarla")
    @commands.has_permissions(manage_guild=True)
    async def ayarla(self, ctx: commands.Context, üye: discord.Member, miktar: int):
        if miktar < 0: return await ctx.send("Miktar 0'dan küçük olamaz.")
        amount_to_change = miktar - self.get_balance(ctx.guild.id, üye.id);
        await ctx.send(f"✅ {üye.mention} kullanıcısının bakiyesi **{self.update_balance(ctx.guild.id, üye.id, amount_to_change):,} LuckCoin** olarak ayarlandı.")


async def setup(bot: commands.Bot):
    await bot.add_cog(EkonomiPrefixCog(bot))