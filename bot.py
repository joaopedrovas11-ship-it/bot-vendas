import os
from pathlib import Path
import stat
from threading import Thread
import discord
from discord.ext import commands
from dotenv import load_dotenv
from flask import Flask

# --- SERVIDOR WEB PARA O RENDER NÃO DERRUBAR O BOT ---
app = Flask("")


@app.route("/")
def home():
    return "Bot está online!"


def run_server():
    # O Render injeta a porta automaticamente na variável de ambiente PORT
    port = int(os.environ.get("PORT", 8080))
    # É obrigatório usar host="0.0.0.0"
    app.run(host="0.0.0.0", port=port)


def keep_alive():
    t = Thread(target=run_server, daemon=True)
    t.start()


# -----------------------------------------------------

# --- CORREÇÃO DE PERMISSÕES PARA A DISCLOUD/LINUX ---
BASE_DIR = Path(__file__).resolve().parent
try:
    os.chmod(BASE_DIR, stat.S_IRWXU | stat.S_IRWXG | stat.S_IRWXO)
except Exception as e:
    print(f"⚠️ Aviso de permissão de pasta: {e}")
# ---------------------------------------------------

from cogs.setup import Setup
from cogs.store import Store
from cogs.tickets import Tickets
from database import init_db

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
            command_prefix="!", intents=intents, help_command=None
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


if __name__ == "__main__":
    # 1. Inicia o servidor Web na porta do Render
    keep_alive()

    # 2. Inicia o bot do Discord
    bot = LojaBot()
    bot.run(TOKEN)