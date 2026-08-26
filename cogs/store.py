import discord
from discord import app_commands
from discord.ext import commands
from database import set_setting, get_settings


# --- VIEW DO PAINEL (MENU DE SELEÇÃO) ---
class StoreDropdown(discord.ui.Select):
    def __init__(self, loja_nome: str, produtos: dict):
        self.loja_nome = loja_nome
        self.produtos = produtos

        options = []
        for id_prod, info in produtos.items():
            # Trata descrição e preço de forma segura
            preco = float(info.get('preco', 0.0))
            desc = info.get('descricao', '')[:50]  # Garante limite de caracteres

            options.append(
                discord.SelectOption(
                    label=info.get('nome', 'Sem nome')[:100],
                    value=id_prod,
                    description=f"R$ {preco:.2f} - {desc}" if desc else f"R$ {preco:.2f}",
                    emoji="🛒"
                )
            )

        super().__init__(
            custom_id=f"store_select_{loja_nome.lower()}",  # ID fixo para persistência
            placeholder=f"Escolha um produto da loja {loja_nome.upper()}...",
            min_values=1,
            max_values=1,
            options=options if options else [discord.SelectOption(label="Nenhum produto cadastrado", value="none")]
        )

    async def callback(self, interaction: discord.Interaction):
        if self.values[0] == "none":
            await interaction.response.send_message("❌ Nenhum produto disponível nesta loja.", ephemeral=True)
            return

        prod_id = self.values[0]
        produto = self.produtos.get(prod_id)

        if not produto:
            await interaction.response.send_message("❌ Este produto não está mais disponível.", ephemeral=True)
            return

        # Chama a função de criar o ticket passando o produto selecionado
        from cogs.tickets import criar_ticket_compra
        await criar_ticket_compra(interaction, self.loja_nome, produto)


class StoreView(discord.ui.View):
    def __init__(self, loja_nome: str, produtos: dict):
        super().__init__(timeout=None)  # Sem timeout
        self.add_item(StoreDropdown(loja_nome, produtos))


# --- COG DE COMANDOS DA LOJA ---
class Store(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="produto_adicionar", description="Adiciona um produto a uma loja específica.")
    @app_commands.describe(
        loja="Nome da loja onde o produto será inserido",
        nome="Nome do produto",
        preco="Preço do produto (Ex: 15.50)",
        chave_pix="Sua chave PIX para esta loja (CPF, E-mail, Celular ou Aleatória)",
        descricao="Descrição breve do produto"
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def produto_adicionar(
        self,
        interaction: discord.Interaction,
        loja: str,
        nome: str,
        preco: float,
        chave_pix: str,
        descricao: str
    ):
        if preco < 0:
            await interaction.response.send_message("❌ O preço não pode ser negativo!", ephemeral=True)
            return

        guild = interaction.guild
        loja_limpa = loja.strip().lower()
        shop_key = f"{guild.id}_{loja_limpa}"

        # Busca produtos atuais da loja
        produtos = get_settings(shop_key, "produtos") or {}

        if len(produtos) >= 25:
            await interaction.response.send_message(
                "❌ O Discord permite no máximo **25 produtos** por painel de seleção.",
                ephemeral=True
            )
            return

        # =======================================================
        # GERAÇÃO SEGURA DO ID (Evita sobrescrever produtos)
        # =======================================================
        numeros_ids = []
        for k in produtos.keys():
            if k.startswith("prod_"):
                parte_num = k.replace("prod_", "")
                if parte_num.isdigit():
                    numeros_ids.append(int(parte_num))

        proximo_id = max(numeros_ids, default=0) + 1
        prod_id = f"prod_{proximo_id}"

        produtos[prod_id] = {
            "nome": nome.strip(),
            "preco": float(preco),
            "chave_pix": chave_pix.strip(),
            "descricao": descricao.strip()
        }

        set_setting(shop_key, "produtos", produtos)

        await interaction.response.send_message(
            f"✅ Produto **{nome}** (R$ {preco:.2f}) cadastrado na loja `{loja_limpa}` com ID `{prod_id}`!\n"
            f"💡 Lembre-se de reenviar o painel com `/painel_enviar` para atualizar as opções.",
            ephemeral=True
        )

    @app_commands.command(name="painel_enviar", description="Envia o painel de compras para o canal da loja.")
    @app_commands.describe(loja="Nome da loja")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def painel_enviar(self, interaction: discord.Interaction, loja: str):
        guild = interaction.guild
        loja_limpa = loja.strip().lower()
        shop_key = f"{guild.id}_{loja_limpa}"

        produtos = get_settings(shop_key, "produtos") or {}

        if not produtos:
            await interaction.response.send_message(
                f"❌ A loja `{loja_limpa}` ainda não tem produtos cadastrados! Use `/produto_adicionar` primeiro.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"🛍️ LOJA - {loja_limpa.upper()}",
            description="Selecione abaixo o produto que deseja comprar para abrir um carrinho de atendimento privado.",
            color=discord.Color.blue()
        )
        embed.set_footer(text="Após selecionar, seu ticket será aberto automaticamente.")

        view = StoreView(loja_limpa, produtos)
        await interaction.channel.send(embed=embed, view=view)
        await interaction.response.send_message(f"✅ Painel da loja `{loja_limpa}` enviado com sucesso!", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Store(bot))