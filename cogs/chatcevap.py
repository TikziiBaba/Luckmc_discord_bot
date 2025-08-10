# cogs/yardim_cog.py
import discord
from discord.ext import commands
import random


witty_lines = [
    "Süper kahraman gibi indim! Neye ihtiyacın vardı, fani?",
    "Birisi yardım mı istedi? Şimşek hızında geldim!",
    "Gölgelerin arasından süzüldüm... Komutlarımı mı merak ettin?",
    "Pelerinimi savurarak geldim! İşte yapabildiklerim:",
    "Yardım sinyalini aldım! Görevim komutlarımı göstermek.",
    "Beni çağırdığını duydum. Merak etme, en iyi yardımcın burada!",
    "Ne yani, bütün işi yine ben mi yapacağım? Pekala, işte komutlarım:"
]

class YardimCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        
        print(f"[{message.guild.name}] #{message.channel.name} | {message.author}: {message.content}")

        if message.author.bot:
            return

        mention = f'<@{self.bot.user.id}>'
        
        
        if message.content.strip() == mention:
            print(f"----> MENTION ALGILANDI! Kullanıcı: {message.author}")
            
            selected_line = random.choice(witty_lines)
            
           
            embed = discord.Embed(
                title="✨ LuckMC Bot Hizmetinizde!",
                description=f"**{selected_line}**\n\nAşağıda kullanabileceğin komutların bir listesi bulunuyor.",
                color=discord.Color.gold()
            )
            command_list = []
            for cmd in self.bot.tree.get_commands():
                command_list.append(f"</{cmd.name}:{cmd.id}> - *{cmd.description}*")
            if command_list:
                embed.add_field(name="🤖 Slash Komutlarım", value="\n".join(command_list), inline=False)
            embed.set_footer(text="Komutun üzerine tıklayarak kolayca kullanabilirsin!")
            embed.set_thumbnail(url=self.bot.user.display_avatar.url)
            await message.channel.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(YardimCog(bot))