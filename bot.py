import os
import stat
from pathlib import Path
import discord
from discord.ext import commands
from dotenv import load_dotenv

# --- CORREÇÃO DE PERMISSÕES PARA A DISCLOUD ---
BASE_DIR = Path(__file__).resolve().parent
try:
    # Dá permissão total (leitura/escrita) na pasta do bot no Linux
    os.chmod(BASE_DIR, stat.S_IRWXU | stat.S_IRWXG | stat.S_IRWXO)
except Exception as e:
    print(f"⚠️ Aviso de permissão de pasta: {e}")
# ----------------------------------------------

from database import init_db
from cogs.store import Store
from cogs.tickets import Tickets
from cogs.setup import Setup

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN não foi definido no arquivo .env")

# ID DO SEU SERVIDOR
GUILD_ID = 1531990205001765054

# Configuração de Intents
intents = discord.Intents.default()
intents.members = True
intents.message_content = True


class LojaBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        # Inicializa o banco de dados
        init_db()

        # Carrega os Cogs
        await self.add_cog(Store(self))
        await self.add_cog(Tickets(self))
        await self.add_cog(Setup(self))

        # Sincroniza os comandos no seu servidor
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)

        print("✅ Slash commands sincronizados no servidor.")

    async def on_ready(self):
        print(f"🤖 Bot online: {self.user} (ID: {self.user.id})")


bot = LojaBot()
bot.run(TOKEN)