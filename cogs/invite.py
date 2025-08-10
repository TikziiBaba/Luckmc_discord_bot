import discord
from discord.ext import commands
from discord import app_commands, TextChannel
import sqlite3
import json
import os
import datetime

class DavetLogSistemi(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config_file = 'davet_config.json'
        self.config = self._load_config()
        self.db = sqlite3.connect('moderasyon.db') 
        self.cursor = self.db.cursor()
        self._setup_database()
        self.invite_cache = {}

    def _load_config(self):
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        return {}

    def _save_config(self):
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)

    def _setup_database(self):
       
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS invites (
                guild_id INTEGER NOT NULL,
                inviter_id INTEGER NOT NULL,
                invitee_id INTEGER NOT NULL,
                PRIMARY KEY (guild_id, invitee_id)
            )
        ''')
        self.db.commit()

    async def _cache_invites(self):
        for guild in self.bot.guilds:
            try:
                
                self.invite_cache[guild.id] = {invite.code: invite.uses for invite in await guild.invites()}
            except discord.Forbidden:
                print(f"HATA: '{guild.name}' sunucusunda davetleri görme izni yok.")

    @commands.Cog.listener()
    async def on_ready(self):
        await self._cache_invites()
        print("Davet Log Sistemi hazır, davetler önbelleğe alındı.")

    @commands.Cog.listener()
    async def on_guild_join(self, guild):
        await self._cache_invites()

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild = member.guild
        if not guild.me.guild_permissions.manage_guild:
            return

        try:
            invites_after = await guild.invites()
            invites_before = self.invite_cache.get(guild.id, {})
            inviter = None

            for invite in invites_after:
                if invite.code in invites_before and invite.uses > invites_before.get(invite.code, 0):
                    inviter = invite.inviter
                    self.cursor.execute("INSERT OR IGNORE INTO invites (guild_id, inviter_id, invitee_id) VALUES (?, ?, ?)",
                                        (guild.id, inviter.id, member.id))
                    self.db.commit()
                    break
            
            self.invite_cache[guild.id] = {i.code: i.uses for i in invites_after}

           
            guild_config = self.config.get(str(guild.id))
            if guild_config and 'log_channel_id' in guild_config:
                log_channel = self.bot.get_channel(guild_config['log_channel_id'])
                if log_channel:
                    if inviter:
                        
                        self.cursor.execute("SELECT COUNT(*) FROM invites WHERE guild_id = ? AND inviter_id = ?", (guild.id, inviter.id))
                        total_invites = self.cursor.fetchone()[0]
                        
                        embed = discord.Embed(
                            description=f"✅ {member.mention}, **{inviter.name}** tarafından sunucuya davet edildi.",
                            color=discord.Color.green(),
                            timestamp=datetime.datetime.now()
                        )
                        embed.set_author(name=f"{member.name} Katıldı!", icon_url=member.display_avatar.url)
                        embed.set_footer(text=f"{inviter.name} toplam {total_invites} davete ulaştı.")
                        await log_channel.send(embed=embed)
                    else:
                       
                        embed = discord.Embed(
                            description=f"👋 {member.mention} sunucuya katıldı ancak davet edeni bulunamadı (Özel URL veya bilinmeyen bir link olabilir).",
                            color=discord.Color.yellow()
                        )
                        await log_channel.send(embed=embed)

        except Exception as e:
            print(f"on_member_join (davet) hatası: {e}")

    @app_commands.command(name="setupdavet", description="Yeni üye katılım loglarının gönderileceği kanalı ayarlar.")
    @app_commands.default_permissions(manage_guild=True)
    async def setupdavet(self, interaction: discord.Interaction, kanal: TextChannel):
        guild_id = str(interaction.guild.id)
        self.config[guild_id] = {'log_channel_id': kanal.id}
        self._save_config()
        await interaction.response.send_message(f"✅ Davet log kanalı başarıyla {kanal.mention} olarak ayarlandı.", ephemeral=True)

    @app_commands.command(name="davet", description="Bir üyenin davet istatistiklerini gösterir.")
    @app_commands.describe(üye="İstatistiklerini görmek istediğiniz üye (isteğe bağlı).")
    async def davet(self, interaction: discord.Interaction, üye: discord.Member = None):
        target_user = üye or interaction.user
        
        self.cursor.execute("SELECT invitee_id FROM invites WHERE guild_id = ? AND inviter_id = ?",
                            (interaction.guild.id, target_user.id))
        results = self.cursor.fetchall()
        
        total_invites = len(results)
        left_count = 0
        
        if total_invites > 0:
            for r in results:
                invitee_id = r[0]
                if interaction.guild.get_member(invitee_id) is None:
                    left_count += 1
        
        real_invites = total_invites - left_count

        embed = discord.Embed(
            title=f"📈 {target_user.display_name} Davet İstatistikleri",
            color=discord.Color.blue(),
            timestamp=datetime.datetime.now()
        )
        embed.set_thumbnail(url=target_user.display_avatar.url)
        embed.add_field(name="✅ Gerçek Davet", value=f"**{real_invites}** üye", inline=True)
        embed.add_field(name="❌ Ayrılan Davet", value=f"**{left_count}** üye", inline=True)
        embed.add_field(name="📊 Toplam Davet", value=f"**{total_invites}** üye", inline=True)
        
        await interaction.response.send_message(embed=embed)

async def setup(bot: commands.Bot):
    await bot.add_cog(DavetLogSistemi(bot))