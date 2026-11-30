import discord
from discord.ext import commands
import os
from flask import Flask
from threading import Thread
import asyncio

app = Flask('')
@app.route('/')
def home():
    return "Bot dziala!"
def run():
    app.run(host='0.0.0.0', port=8080)
Thread(target=run).start()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)
@bot.event
async def on_member_join(member):
    channel = discord.utils.get(member.guild.text_channels, name="powitalnia")
    if channel:
        embed = discord.Embed(title=f"Witaj na serwerze, {member.name}! 👋", description=f"Cześć {member.mention}!\n\nCieszymy się, że do nas dołączyłeś!\nJesteś naszym **{member.guild.member_count}** członkiem!", color=discord.Color.green())
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text="Miłego pobytu!")
        await channel.send(embed=embed)

# --- MODAL DO WPISANIA PROBLEMU ---
class TicketModal(discord.ui.Modal):
    def __init__(self, kategoria):
        super().__init__(title=f"Ticket: {kategoria}")
        self.kategoria = kategoria
        self.problem = discord.ui.TextInput(label="Opisz swój problem", placeholder="Napisz tutaj szczegółowo o co chodzi...", style=discord.TextStyle.paragraph, required=True, max_length=1000)
        self.add_item(self.problem)

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        user = interaction.user
        # sprawdź czy ma już ticket
        for channel in guild.channels:
            if channel.name == f"ticket-{user.name.lower()}":
                await interaction.response.send_message(f"Masz już otwarty ticket: {channel.mention}", ephemeral=True)
                return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)
        }
        channel = await guild.create_text_channel(f"ticket-{user.name}", overwrites=overwrites)
        await interaction.response.send_message(f"Utworzono Twój ticket: {channel.mention}", ephemeral=True)

        embed = discord.Embed(title=f"🎫 Nowy Ticket - {self.kategoria}", color=discord.Color.blurple())
        embed.add_field(name="Użytkownik", value=user.mention, inline=False)
        embed.add_field(name="Kategoria", value=self.kategoria, inline=False)
        embed.add_field(name="Problem / Opis", value=self.problem.value, inline=False)
        embed.set_footer(text=f"ID: {user.id}")
        await channel.send(f"{user.mention}", embed=embed, view=CloseView())

# --- WYBÓR KATEGORII ---
class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Pytania do Administracji", emoji="❓", description="Masz pytanie do administracji?"),
            discord.SelectOption(label="Pytanie o współprace", emoji="🤝", description="Chcesz podjąć współpracę?"),
            discord.SelectOption(label="Zgłoś błąd", emoji="🐛", description="Znalazłeś błąd na serwerze?"),
            discord.SelectOption(label="Zgłoś gracza", emoji="🚨", description="Zgłoś gracza łamiącego regulamin"),
            discord.SelectOption(label="Rekrutacja na administratora", emoji="🛡️", description="Chcesz zostać administratorem?"),
            discord.SelectOption(label="Rekrutacja do królestwa", emoji="👑", description="Chcesz dołączyć do królestwa?"),
            discord.SelectOption(label="Prośba o sojusz/wsparcie", emoji="🤲", description="Sojusz lub wsparcie"),
            discord.SelectOption(label="Inne", emoji="📦", description="Inna sprawa"),
        ]
        super().__init__(placeholder="Wybierz kategorię ticketa...", min_values=1, max_values=1, options=options, custom_id="ticket_select")

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(TicketModal(self.values[0]))

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())

class CloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.claimed_by = None
        
        @discord.ui.button(label="✅ Przyjmij Ticket", style=discord.ButtonStyle.success, custom_id="claim_ticket")
        async def claim_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
            # Sprawdź czy to admin
            if not interaction.user.guild_permissions.manage_messages:
                await interaction.response.send_message("❌ Tylko admin może przyjąć ticket!", ephemeral=True)
                return
    
            if self.claimed_by is not None:
                await interaction.response.send_message(f"❌ Ten ticket już przyjął {self.claimed_by.mention}!", ephemeral=True)
                return
    
            self.claimed_by = interaction.user
            button.label = f"Przyjęty przez {interaction.user.name}"
            button.disabled = True
            button.style = discord.ButtonStyle.secondary
    
            await interaction.response.send_message(f"✅ Ticket przyjęty przez {interaction.user.mention}! Zajmie się Twoją sprawą.", ephemeral=False)
            await interaction.message.edit(view=self)
    
            # Opcjonalnie zmień nazwę kanału
            try:
                await interaction.channel.edit(name=f"✅-{interaction.channel.name}")
            except:
                pass
            self.add_item(TicketSelect())

class CloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="🔒 Zamknij Ticket", style=discord.ButtonStyle.red, custom_id="zamknij_ticket")
    async def zamknij(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Zamykanie ticketa za 3 sekundy...")
        await asyncio.sleep(3)
        await interaction.channel.delete()

@bot.event
async def on_ready():
    print(f"Zalogowano jako {bot.user}")
    bot.add_view(TicketView())
    bot.add_view(CloseView())
    try:
        synced = await bot.tree.sync()
        print(f"Zsynchronizowano {len(synced)} komend")
    except Exception as e:
        print(e)

@bot.tree.command(name="ticket-panel", description="Wysyla panel do tworzenia ticketow")
async def ticket_panel(interaction: discord.Interaction):
    embed = discord.Embed(title="🎫 Pomoc - Tickety", description="Masz sprawę do administracji?\n\n**Wybierz kategorię poniżej, opisz problem i poczekaj na odpowiedź!**", color=discord.Color.blurple())
    await interaction.response.send_message(embed=embed, view=TicketView())

bot.run(os.getenv("DISCORD_TOKEN"))

