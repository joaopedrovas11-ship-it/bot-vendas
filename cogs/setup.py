import discord
from discord import app_commands
from discord.ext import commands
from database import set_setting, get_settings


class Setup(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # =========================================================
    # COMANDO: REMOVER PRODUTO
    # =========================================================
    @app_commands.command(
        name="produto_remover",
        description="Remove um produto de uma loja."
    )
    @app_commands.describe(
        loja="Nome da loja",
        produto="ID do produto que deseja remover (ex: prod_1)"
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def produto_remover(
        self,
        interaction: discord.Interaction,
        loja: str,
        produto: str
    ):
        try:
            guild = interaction.guild
            loja_nome = loja.strip().lower()
            shop_key = f"{guild.id}_{loja_nome}"

            produtos = get_settings(shop_key, "produtos") or {}

            if not produtos:
                await interaction.response.send_message(
                    f"❌ A loja `{loja}` não possui produtos cadastrados.",
                    ephemeral=True
                )
                return

            if produto not in produtos:
                await interaction.response.send_message(
                    f"❌ O produto `{produto}` não foi encontrado na loja `{loja}`.\n\n"
                    f"💡 Use um ID válido como `prod_1`, `prod_2`, etc.",
                    ephemeral=True
                )
                return

            produto_removido = produtos[produto]
            del produtos[produto]
            set_setting(shop_key, "produtos", produtos)

            try:
                preco_formatado = f"{float(produto_removido.get('preco', 0)):.2f}"
            except (ValueError, TypeError):
                preco_formatado = "0.00"

            await interaction.response.send_message(
                f"🗑️ **Produto removido com sucesso!**\n\n"
                f"📦 Produto: **{produto_removido.get('nome', 'Desconhecido')}**\n"
                f"💰 Valor: **R$ {preco_formatado}**\n"
                f"🏪 Loja: `{loja}`\n"
                f"🆔 ID: `{produto}`",
                ephemeral=True
            )
        except Exception as e:
            print(f"❌ ERRO NO PRODUTO_REMOVER: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(f"❌ Ocorreu um erro: `{e}`", ephemeral=True)

    # =========================================================
    # COMANDO: SETUP
    # =========================================================
    @app_commands.command(
        name="setup",
        description="Configura uma loja. Use nomes diferentes para cada loja!"
    )
    @app_commands.describe(
        nome_loja="Nome único da loja (ex: vip, itens, moedas)",
        canal_loja="Canal onde o painel dessa loja ficará.",
        categoria_tickets="Categoria onde os tickets dessa loja serão abertos.",
        canal_logs="Canal onde os logs dessa loja serão enviados."
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def setup(
        self,
        interaction: discord.Interaction,
        nome_loja: str,
        canal_loja: discord.TextChannel,
        categoria_tickets: discord.CategoryChannel,
        canal_logs: discord.TextChannel
    ):
        try:
            guild = interaction.guild
            nome_loja_limpo = nome_loja.strip()
            shop_key = f"{guild.id}_{nome_loja_limpo.lower()}"

            categoria_loja_id = (
                canal_loja.category.id
                if canal_loja.category
                else 0
            )

            # Salva no banco de dados (rápido e direto)
            set_setting(shop_key, "category_id", categoria_loja_id)
            set_setting(shop_key, "shop_channel_id", canal_loja.id)
            set_setting(shop_key, "ticket_category_id", categoria_tickets.id)
            set_setting(shop_key, "log_channel_id", canal_logs.id)
            set_setting(shop_key, "shop_name", nome_loja_limpo)

            lojas = get_settings(guild.id, "shops") or []

            if nome_loja_limpo.lower() not in [s.lower() for s in lojas]:
                lojas.append(nome_loja_limpo.lower())
                set_setting(guild.id, "shops", lojas)

            # Resposta direta instantânea!
            await interaction.response.send_message(
                f"✅ **Loja `{nome_loja_limpo}` configurada com sucesso!**\n\n"
                f"🛒 **Canal:** {canal_loja.mention}\n"
                f"🎫 **Tickets:** `{categoria_tickets.name}`\n"
                f"📋 **Logs:** {canal_logs.mention}\n\n"
                f"Agora use:\n"
                f"`/produto_adicionar` para cadastrar produtos nesta loja.",
                ephemeral=True
            )

        except Exception as e:
            print(f"❌ ERRO NO SETUP: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    f"❌ **Erro ao salvar configurações:**\n`{e}`",
                    ephemeral=True
                )


# =============================================================
# CARREGAMENTO DO COG
# =============================================================
async def setup(bot):
    await bot.add_cog(Setup(bot))