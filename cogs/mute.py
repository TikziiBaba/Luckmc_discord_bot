# cogs/mute.py

import discord
from discord.ext import commands
from discord import Member, User
import datetime
import re


def parse_duration_to_timedelta(duration_str: str) -> datetime.timedelta:
    """'1d', '12h', '30m', '10s' gibi süreleri timedelta nesnesine çevirir."""
    regex = re.compile(r"(\d+)([smhd])")
    matches = regex.findall(duration_str.lower())
    if not matches:
        raise commands.BadArgument("Geçersiz süre formatı. Örnek: 1d, 12h, 30m, 10s")
    
    total_seconds = 0
    for value, unit in matches:
        value = int(value)
        if unit == 's': total_seconds += value
        elif unit == 'm': total_seconds += value * 60
        elif unit == 'h': total_seconds += value * 3600
        elif unit == 'd': total_seconds += value * 86400
    return datetime.timedelta(seconds=total_seconds)

class MuteCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        
        self.warnings = {}  

    
    def is_staff():
        async def predicate(ctx: commands.Context) -> bool:
            staff_role_name = "Yetkili" 
            staff_role = discord.utils.get(ctx.guild.roles, name=staff_role_name)
            if staff_role is None:
                if ctx.author.guild_permissions.administrator: return True
                await ctx.send(f"❌ `{staff_role_name}` adında bir rol bulunamadı.", delete_after=10)
                return False
            return staff_role in ctx.author.roles or ctx.author.guild_permissions.administrator
        return commands.check(predicate)

 
    @commands.command(name="mute")
    @is_staff()
    async def mute(self, ctx: commands.Context, member: Member, duration: str, *, reason: str = "Belirtilmedi"):
        """Bir üyeyi belirtilen süre boyunca susturur (Zaman Aşımı)."""
        try:
            duration_timedelta = parse_duration_to_timedelta(duration)
            if duration_timedelta.total_seconds() > 2419200: 
                 await ctx.send("❌ Susturma süresi en fazla 28 gün olabilir.")
                 return

            await member.timeout(duration_timedelta, reason=f"{ctx.author.name} tarafından: {reason}")
            embed = discord.Embed(title="✅ Üye Susturuldu", description=f"**Kullanıcı:** {member.mention}\n**Süre:** {duration}\n**Sebep:** {reason}", color=discord.Color.orange())
            embed.set_footer(text=f"İşlemi yapan yetkili: {ctx.author.display_name}")
            await ctx.send(embed=embed)
        except commands.BadArgument as e: await ctx.send(str(e))
        except discord.Forbidden: await ctx.send("❌ Hata: Bu üyeyi susturmak için yetkim yok veya rolü benim rolümden daha yüksek.")
        except Exception as e: await ctx.send(f"❌ Bir hata oluştu: {e}")

    
    @commands.command(name="unmute")
    @is_staff()
    async def unmute(self, ctx: commands.Context, member: Member, *, reason: str = "Susturma kaldırıldı"):
        """Bir üyenin susturmasını (Zaman Aşımı) kaldırır."""
        try:
            await member.timeout(None, reason=f"{ctx.author.name} tarafından: {reason}")
            embed = discord.Embed(title="✅ Susturma Kaldırıldı", description=f"**Kullanıcı:** {member.mention}\n**Sebep:** {reason}", color=discord.Color.green())
            embed.set_footer(text=f"İşlemi yapan yetkili: {ctx.author.display_name}")
            await ctx.send(embed=embed)
        except discord.Forbidden: await ctx.send("❌ Hata: Bu üyenin susturmasını kaldırmak için yetkim yok veya rolü benim rolümden daha yüksek.")
        except Exception as e: await ctx.send(f"❌ Bir hata oluştu: {e}")
        
   
    @commands.command(name="ban")
    @is_staff()
    async def ban(self, ctx: commands.Context, member: Member, *, reason: str = "Belirtilmedi"):
        """Bir üyeyi sunucudan yasaklar."""
        try:
            await member.ban(reason=f"{ctx.author.name} tarafından: {reason}")
            embed = discord.Embed(title="✅ Üye Yasaklandı", description=f"**Kullanıcı:** {member.mention}\n**Sebep:** {reason}", color=discord.Color.red())
            embed.set_footer(text=f"İşlemi yapan yetkili: {ctx.author.display_name}")
            await ctx.send(embed=embed)
        except discord.Forbidden: await ctx.send("❌ Hata: Bu üyeyi yasaklamak için yetkim yok.")

  
    @commands.command(name="unban")
    @is_staff()
    async def unban(self, ctx: commands.Context, user_identifier: str, *, reason: str = "Yasak kaldırma"):
        """Bir üyenin yasağını ID ile kaldırır."""
        try:
            user_id = int(user_identifier)
            banned_user = await self.bot.fetch_user(user_id)
            await ctx.guild.unban(banned_user, reason=f"{ctx.author.name} tarafından: {reason}")
            embed = discord.Embed(title="✅ Yasak Kaldırıldı", description=f"**Kullanıcı:** {banned_user.mention}\n**Sebep:** {reason}", color=discord.Color.green())
            embed.set_footer(text=f"İşlemi yapan yetkili: {ctx.author.display_name}")
            await ctx.send(embed=embed)
        except ValueError: await ctx.send("❌ Geçersiz ID formatı. Lütfen geçerli bir kullanıcı ID'si girin.")
        except discord.NotFound: await ctx.send(f"❌ `{user_identifier}` ID'li kullanıcı yasaklılar listesinde bulunamadı.")
        except discord.Forbidden: await ctx.send("❌ Hata: Yasak kaldırmak için yetkim yok.")
        except Exception as e: await ctx.send(f"❌ Bir hata oluştu: {e}")

   
    @commands.command(name="uyarı")
    @is_staff()
    async def uyari(self, ctx: commands.Context, member: Member, *, reason: str):
        """Bir üyeye uyarı verir."""
        guild_id = ctx.guild.id
        user_id = member.id

        self.warnings.setdefault(guild_id, {}).setdefault(user_id, []).append({
            "moderator_id": ctx.author.id,
            "reason": reason,
            "timestamp": datetime.datetime.now(datetime.timezone.utc)
        })

        embed = discord.Embed(title="⚠️ Üye Uyarıldı", description=f"**Kullanıcı:** {member.mention}\n**Sebep:** {reason}", color=discord.Color.yellow())
        embed.set_footer(text=f"İşlemi yapan yetkili: {ctx.author.display_name}")
        await ctx.send(embed=embed)

    
    @commands.command(name="uyarılist", aliases=['uyarılar'])
    @is_staff()
    async def uyarilist(self, ctx: commands.Context, member: Member):
        """Bir üyenin tüm uyarılarını listeler."""
        guild_id = ctx.guild.id
        user_id = member.id

        user_warnings = self.warnings.get(guild_id, {}).get(user_id, [])

        if not user_warnings:
            await ctx.send(f"✅ {member.mention} kullanıcısının hiç uyarısı bulunmuyor.")
            return

        embed = discord.Embed(title=f"🚨 {member.display_name} Uyarı Listesi", color=discord.Color.blue())
        for idx, warn in enumerate(user_warnings, 1):
            moderator = self.bot.get_user(warn["moderator_id"]) or f"ID: {warn['moderator_id']}"
            timestamp_str = f"<t:{int(warn['timestamp'].timestamp())}:F>"
            embed.add_field(
                name=f"#{idx}. Uyarı",
                value=f"**Yetkili:** {moderator}\n**Sebep:** {warn['reason']}\n**Tarih:** {timestamp_str}",
                inline=False
            )
        await ctx.send(embed=embed)

async def setup(bot: commands.Bot):
    """Bu cog'u bota ekleyen ana fonksiyon."""
    await bot.add_cog(MuteCog(bot))