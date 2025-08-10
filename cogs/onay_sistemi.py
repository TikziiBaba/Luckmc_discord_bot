import discord
from discord.ext import commands
from discord import app_commands
import json
import os
import datetime


class OnayView(discord.ui.View):
    def __init__(self):
        
        super().__init__(timeout=None)

    def _load_config(self):
        if os.path.exists('onay_config.json'):
            with open('onay_config.json', 'r') as f:
                return json.load(f)
        return {}

    
    @discord.ui.button(label="Onayla", style=discord.ButtonStyle.green, custom_id="onay_sistemi:onayla")
    async def onayla_button(self, interaction: discord.Interaction, button: discord.ui.Button):
       
        if not interaction.user.guild_permissions.manage_roles:
            await interaction.response.send_message("Bu butonu kullanmak için 'Rolleri Yönet' yetkisine sahip olmalısınız.", ephemeral=True)
            return

       
        try:
            user_id = int(interaction.message.embeds[0].footer.text)
            member = interaction.guild.get_member(user_id)
        except (ValueError, IndexError):
            return await interaction.response.send_message("Başvuran kullanıcı bilgisi alınamadı. Embed formatı bozulmuş olabilir.", ephemeral=True)

        if not member:
            return await interaction.response.send_message("Kullanıcı artık bu sunucuda değil.", ephemeral=True)

       
        config = self._load_config()
        guild_config = config.get(str(interaction.guild.id))
        if not guild_config:
            return await interaction.response.send_message("Onay sistemi ayarları bu sunucu için bulunamadı.", ephemeral=True)

        onay_rol = interaction.guild.get_role(guild_config['onay_rolu_id'])
        if not onay_rol:
            return await interaction.response.send_message("Kurulumda belirtilen Onay rolü bulunamadı veya silinmiş.", ephemeral=True)

       
        try:
            await member.add_roles(onay_rol)
        except discord.Forbidden:
            return await interaction.response.send_message("Botun rolü, bu rolü vermek için yeterli değil. Lütfen botun rolünü roller listesinde yukarı taşıyın.", ephemeral=True)

        
        original_embed = interaction.message.embeds[0]
        new_embed = discord.Embed(
            title="✅ Başvuru Onaylandı",
            description=original_embed.description,
            color=discord.Color.green()
        )
        new_embed.add_field(name="Başvuran", value=member.mention, inline=True)
        new_embed.add_field(name="Onaylayan Yetkili", value=interaction.user.mention, inline=True)
        new_embed.set_footer(text=f"ID: {member.id}")

       
        await interaction.message.edit(embed=new_embed, view=None)
        await interaction.response.send_message(f"{member.mention} kullanıcısının başvurusu onaylandı.", ephemeral=True)


    
    @discord.ui.button(label="Reddet", style=discord.ButtonStyle.red, custom_id="onay_sistemi:reddet")
    async def reddet_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        
        if not interaction.user.guild_permissions.manage_roles:
            await interaction.response.send_message("Bu butonu kullanmak için 'Rolleri Yönet' yetkisine sahip olmalısınız.", ephemeral=True)
            return

        try:
            user_id = int(interaction.message.embeds[0].footer.text)
            member = interaction.guild.get_member(user_id)
        except (ValueError, IndexError):
            return await interaction.response.send_message("Başvuran kullanıcı bilgisi alınamadı.", ephemeral=True)

        if not member:
            return await interaction.response.send_message("Kullanıcı artık bu sunucuda değil.", ephemeral=True)

        config = self._load_config()
        guild_config = config.get(str(interaction.guild.id))
        if not guild_config:
            return await interaction.response.send_message("Onay sistemi ayarları bulunamadı.", ephemeral=True)

        red_rol = interaction.guild.get_role(guild_config['red_rolu_id'])
        if not red_rol:
             return await interaction.response.send_message("Kurulumda belirtilen Red rolü bulunamadı veya silinmiş.", ephemeral=True)

        try:
            await member.add_roles(red_rol)
        except discord.Forbidden:
             return await interaction.response.send_message("Botun rolü, bu rolü vermek için yeterli değil. Lütfen botun rolünü roller listesinde yukarı taşıyın.", ephemeral=True)
        
        original_embed = interaction.message.embeds[0]
        new_embed = discord.Embed(
            title="❌ Başvuru Reddedildi",
            description=original_embed.description,
            color=discord.Color.red()
        )
        new_embed.add_field(name="Başvuran", value=member.mention, inline=True)
        new_embed.add_field(name="Reddeden Yetkili", value=interaction.user.mention, inline=True)
        new_embed.set_footer(text=f"ID: {member.id}")

        await interaction.message.edit(embed=new_embed, view=None)
        await interaction.response.send_message(f"{member.mention} kullanıcısının başvurusu reddedildi.", ephemeral=True)


class OnaySistemi(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config_file = 'onay_config.json'
        self.config = self._load_config()

    def _load_config(self):
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        return {}

    def _save_config(self):
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=4)

    @app_commands.command(name="setuponay", description="Onay sistemini kurar veya günceller.")
    @app_commands.default_permissions(manage_guild=True) # Sadece yöneticiler kullanabilir
    @app_commands.describe(
        onay_kanali="Kullanıcıların kodlarını göndereceği kanal.",
        log_kanali="Başvuruların yetkililere düşeceği kanal.",
        onay_rolu="Başvuru onaylandığında verilecek rol.",
        red_rolu="Başvuru reddedildiğinde verilecek rol."
    )
    async def setuponay(self, interaction: discord.Interaction, 
                        onay_kanali: discord.TextChannel, 
                        log_kanali: discord.TextChannel, 
                        onay_rolu: discord.Role,
                        red_rolu: discord.Role):
        
        if onay_rolu >= interaction.guild.me.top_role or red_rolu >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                "Verilecek roller botun en yüksek rolünden daha yukarıda olamaz. Lütfen botun rolünü roller listesinde yukarı taşıyın.",
                ephemeral=True
            )
            return

        guild_id = str(interaction.guild.id)
        self.config[guild_id] = {
            'onay_kanali_id': onay_kanali.id,
            'log_kanali_id': log_kanali.id,
            'onay_rolu_id': onay_rolu.id,
            'red_rolu_id': red_rolu.id
        }
        self._save_config()

        embed = discord.Embed(
            title="✅ Onay Başvuru Sistemi",
            description="Lütfen onay kodunuzu veya gerekli bilgiyi bu kanala gönderin.\n\n"
                        "Mesajınız gönderildikten sonra otomatik olarak silinecek ve yetkililere iletilecektir.",
            color=discord.Color.green()
        )
        try:
            await onay_kanali.send(embed=embed)
        except discord.Forbidden:
             await interaction.response.send_message(
                f"Sistem kuruldu ancak {onay_kanali.mention} kanalına mesaj gönderme iznim yok. Lütfen izinleri kontrol edin.",
                ephemeral=True
            )
             return

        await interaction.response.send_message(
            f"Onay sistemi başarıyla kuruldu!\n"
            f"**Onay Kanalı:** {onay_kanali.mention}\n"
            f"**Log Kanalı:** {log_kanali.mention}\n"
            f"**Onay Rolü:** {onay_rolu.mention}\n"
            f"**Red Rolü:** {red_rolu.mention}",
            ephemeral=True
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        guild_id = str(message.guild.id)
        if guild_id not in self.config:
            return
        
        guild_config = self.config[guild_id]
        
        if message.channel.id == guild_config['onay_kanali_id']:
            try:
                await message.delete()
            except discord.Forbidden:
                pass
            
            log_channel = self.bot.get_channel(guild_config['log_kanali_id'])
            if not log_channel:
                print(f"HATA: {message.guild.name} sunucusunda log kanalı (ID: {guild_config['log_kanali_id']}) bulunamadı.")
                return

            log_embed = discord.Embed(
                title="Yeni Onay Başvurusu",
                description=f"**Gönderilen Mesaj/Kod:**\n```{message.content}```",
                color=discord.Color.blue(),
                timestamp=datetime.datetime.now()
            )
            log_embed.set_author(name=f"{message.author.display_name}", icon_url=message.author.display_avatar.url)
            log_embed.set_footer(text=str(message.author.id))

            try:
                await log_channel.send(embed=log_embed, view=OnayView())
            except discord.Forbidden:
                print(f"HATA: {message.guild.name} sunucusunda {log_channel.name} kanalına mesaj gönderme izni yok.")

async def setup(bot: commands.Bot):
    await bot.add_cog(OnaySistemi(bot))
    bot.add_view(OnayView())