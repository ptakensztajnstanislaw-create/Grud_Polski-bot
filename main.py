import discord
from discord.ext import commands
import os
import asyncio
from flask import Flask
from threading import Thread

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

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🎫 Utworz Ticket", style=discord.ButtonStyle.blurple, custom_id="utworz_ticket")
    async def utworz_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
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

        embed = discord.Embed(title="🎫 Nowy Ticket", description=f"{user.mention} utworzyl ticket.\nOpisz swoją sprawę, administracja wkrótce odpowie.", color=discord.Color.orange())
        await channel.send(f"{user.mention}", embed=embed, view=TicketControlView())class TicketModal(discord.ui.Modal, title="Opisz sytuacje"):
    opis = discord.ui.TextInput(label="Opisz swoja sytuacje", style=discord.TextStyle.paragraph, placeholder="Napisz co sie stalo, jak najdokladniej...", required=True, max_length=1000)
    async def on_submit(self, interaction: discord.Interaction):
        kategoria = self.kategoria
        guild = interaction.guild
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        channel = await guild.create_text_channel(name=f"ticket-{interaction.user.name}", overwrites=overwrites)
        embed = discord.Embed(title="Nowy Ticket", description=f"**Kategoria:** {kategoria}\n**Autor:** {interaction.user.mention}\n\n**Opis:**\n{self.opis.value}", color=discord.Color.blue())
        await channel.send(f"{interaction.user.mention}", embed=embed, view=TicketControlView())
        await interaction.response.send_message(f"Ticket utworzony: {channel.mention}", ephemeral=True)

class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Pytania do Administracji", description="Masz pytanie do administracji?", emoji="❓"),
            discord.SelectOption(label="Pytanie o wspolprace", description="Chcesz podjac wspolprace?", emoji="🤝"),
            discord.SelectOption(label="Zglos blad", description="Znalazles blad na serwerze?", emoji="🐛"),
            discord.SelectOption(label="Zglos gracza", description="Zglos gracza lamiacego regulamin", emoji="🚨"),
            discord.SelectOption(label="Rekrutacja na administratora", description="Chcesz zostac administratorem?", emoji="🛡️"),
            discord.SelectOption(label="Rekrutacja do krolestwa", description="Chcesz dolaczyc do krolestwa?", emoji="👑"),discord.SelectOption(label="Prosba o sojusz/wsparcie", description="Sojusz lub wsparcie", emoji="🤝"),
            discord.SelectOption(label="Inne", description="Inna sprawa", emoji="📦"),
        ]
        super().__init__(placeholder="Wybierz kategorie ticketa...", options=options, custom_id="ticket_select")
    async def callback(self, interaction: discord.Interaction):
        modal = TicketModal()
        modal.kategoria = self.values[0]
        await interaction.response.send_modal(modal)

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())

class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="✅ Przyjmij Ticket", style=discord.ButtonStyle.green, custom_id="przyjmij_ticket")
    async def przyjmij(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("Tylko administracja moze przyjac ticket!", ephemeral=True)
            return
        button.disabled = True
        button.label = f"✅ Przyjety przez {interaction.user.name}"
        await interaction.response.edit_message(view=self)
        await interaction.followup.send(f"✅ Ticket zostal przyjety przez {interaction.user.mention}!")
    @discord.ui.button(label="🔒 Zamknij Ticket", style=discord.ButtonStyle.red, custom_id="zamknij_ticket")
    async def zamknij(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Zamykanie ticketa za 3 sekundy...")
        await asyncio.sleep(3)
        await interaction.channel.delete()
        
@bot.event
async def on_ready():
    print(f"Zalogowano jako {bot.user}")
    bot.add_view(TicketView())
    bot.add_view(TicketControlView())
    try:
        synced = await bot.tree.sync()
        print(f"Zsynchronizowano {len(synced)} komend")
    except Exception as e:
        print(e)

@bot.tree.command(name="ticket-panel", description="Wysyla panel do tworzenia ticketow")
async def ticket_panel(interaction: discord.Interaction):
    embed = discord.Embed(title="🎫 Pomoc - Tickety", description="Masz sprawę do administracji?\nKliknij przycisk poniżej, aby utworzyć prywatny ticket!", color=discord.Color.blurple())
    await interaction.response.send_message(embed=embed, view=TicketView())

bot.run(os.getenv("DISCORD_TOKEN"))
