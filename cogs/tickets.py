import discord
from discord.ext import commands
from database import get_settings


# --- BOTOES DENTRO DO TICKET ---
class TicketControlView(discord.ui.View):
    def __init__(self, chave_pix: str):
        super().__init__(timeout=None)
        self.chave_pix = chave_pix

    @discord.ui.button(
        label="Ver PIX",
        style=discord.ButtonStyle.primary,
        emoji="💳",
        custom_id="ver_pix"
    )
    async def ver_pix(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_message(
            f"💳 **Chave PIX para pagamento:**\n"
            f"```{self.chave_pix}```\n"
            f"📋 Copie a chave acima e realize o pagamento.",
            ephemeral=True
        )

    @discord.ui.button(
        label="Fechar Carrinho",
        style=discord.ButtonStyle.red,
        emoji="🔒",
        custom_id="fechar_ticket"
    )
    async def fechar_ticket(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_message(
            "🔒 Este carrinho será deletado em 5 segundos..."
        )

        import asyncio
        await asyncio.sleep(5)

        await interaction.channel.delete()


# --- FUNÇÃO AUXILIAR PARA CRIAR O TICKET ---
async def criar_ticket_compra(
    interaction: discord.Interaction,
    loja_nome: str,
    produto: dict
):
    guild = interaction.guild
    user = interaction.user

    shop_key = f"{guild.id}_{loja_nome.lower()}"

    # Pega a categoria configurada no /setup
    categoria_id = get_settings(shop_key, "ticket_category_id")
    categoria = guild.get_channel(categoria_id) if categoria_id else None

    # Permissões do ticket
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(
            read_messages=False
        ),

        user: discord.PermissionOverwrite(
            read_messages=True,
            send_messages=True,
            attach_files=True
        ),

        guild.me: discord.PermissionOverwrite(
            read_messages=True,
            send_messages=True,
            manage_channels=True
        )
    }

    # Nome do canal
    nome_canal = (
        f"🛒-{user.name}-{produto['nome']}"
        .lower()
        .replace(" ", "-")
    )

    # Cria o canal privado
    ticket_channel = await guild.create_text_channel(
        name=nome_canal,
        category=categoria,
        overwrites=overwrites
    )

    # Responde ao usuário
    await interaction.response.send_message(
        f"✅ Carrinho criado com sucesso! "
        f"Acesse: {ticket_channel.mention}",
        ephemeral=True
    )

    # --- EMBED DO TICKET ---
    embed_ticket = discord.Embed(
        title=f"🛒 Carrinho de Compra - {produto['nome']}",
        description=(
            f"Olá {user.mention}, você iniciou o processo de compra!\n\n"
            "Confira os dados abaixo e realize o pagamento."
        ),
        color=discord.Color.green()
    )

    embed_ticket.add_field(
        name="📦 Produto",
        value=produto["nome"],
        inline=True
    )

    embed_ticket.add_field(
        name="💰 Valor",
        value=f"R$ {produto['preco']:.2f}",
        inline=True
    )

    embed_ticket.add_field(
        name="📝 Descrição",
        value=produto["descricao"],
        inline=False
    )

    embed_ticket.add_field(
        name="🔑 Chave PIX",
        value=(
            f"```{produto['chave_pix']}```\n"
            "Clique em **💳 Ver PIX** para visualizar a chave."
        ),
        inline=False
    )

    embed_ticket.set_footer(
        text="Aguarde um atendente validar seu comprovante."
    )

    # Envia o ticket com os dois botões
    await ticket_channel.send(
        content=f"{user.mention}",
        embed=embed_ticket,
        view=TicketControlView(produto["chave_pix"])
    )


class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot


async def setup(bot):
    await bot.add_cog(Tickets(bot))