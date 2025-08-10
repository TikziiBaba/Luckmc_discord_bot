import discord
from discord.ext import commands
import re

class KontrolCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

        
        self.yasakli_kelimeler = {
            
            "aq", "a.q", "aq.", "a q", "amk", "amq", "amg", "amck", "amcik", "amcık", "amını", "amına",
            "sik", "s!k", "s!q", "siq", "s2k", "skeyim", "sikeyim", "sikerim", "sikik", "sikiş", "sokuk", "sokarım",
            "piç", "pic", "pıç", "p!ç", "p.i.ç",
            "yarak", "yarrak", "yarağım", "yarram", "yarrağım", "yarran", "yrk",
            "göt", "götveren", "göt lalesi", "gto", "g.t",
            "pezevenk", "pezeveng",
            "orospu", "orospu çocuğu", "oç", "oc", "o ç", "o.ç", "orbu", "orosbu", "rsp", "orospucocugu",
            "ibne", "ibnelik",
            "gavat", "gavad", "kavat",
            "puşt", "pust",
            "döl", "döller", "döl israfı", "am",
            "meme",

            
            "salak", "slk", "salaga", "salaklık",
            "aptal", "apdal", "aptallık",
            "gerizekalı", "gerizekali", "grizekalı",
            "beyinsiz", "beyinsiz",
            "şerefsiz", "serefsiz", "şrfz",
            "karaktersiz", "haysiyetsiz", "onursuz",
            "yavşak", "yavsak", "yawsak", "yavş",
            "sürtük", "surtuk",
            "kahpe",
            "mal", "m@l",
            "dingil",
            "dallama", "dalyarak", "dalyarrak",
            "kaltak",
            "soytarı",
            "yelloz",
            "lavuk",
            "zibidi",
            "hıyar",
            "kezban",
            "kıro",
            "hanzo",
            "apaçi",
            "çingene", 
            "ucube",
            "tipe bak",

            
            "mk", "mına", "koyim", "koyayım", "amina koyayim", "aminakoyayim",
            "sg", "siktir", "sittir", "siktir git", "sktir",
            "anneni", "ananı", "anan", "anasını", "annesini", "anana",
            "sülaleni", "sülalen"
        }

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        if message.author.guild_permissions.manage_messages:
            return

        content = message.content.lower()
        
        
        content_no_spaces = content.replace(" ", "")
        
        mesajdaki_kelimeler = {kelime.strip(".,!?*_-/\\") for kelime in content.split()}
        
        
        found_swear = not self.yasakli_kelimeler.isdisjoint(mesajdaki_kelimeler)

       
        if not found_swear:
            for swear in self.yasakli_kelimeler:
                if len(swear) > 2 and swear in content_no_spaces: 
                    found_swear = True
                    break
        
        if found_swear:
            try:
                await message.delete()
                await message.channel.send(
                    f"Hey {message.author.mention}, lütfen sohbet diline dikkat edelim. Küfürlü ve argo ifadeler yasaktır.",
                    delete_after=10
                )
                print(f"Küfür engellendi: {message.author.name} -> {message.content}")
            except discord.Forbidden:
                print(f"Hata: {message.channel.name} kanalında mesaj silme yetkim yok.")
            except Exception as e:
                print(f"Küfür engellenirken bir hata oluştu: {e}")

async def setup(bot: commands.Bot):
    await bot.add_cog(KontrolCog(bot))