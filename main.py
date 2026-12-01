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
        await channel.send(f"{user.mention}", embed=embed, view=TicketControlView())

class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

@discord.ui.button(label="✅ Przyjmij Ticket", style=discord.ButtonStyle.green, custom_id="przyjmij_ticket")
    async def przyjmij(self, interaction: discord.Interaction, button: discord.ui.Button):
        # tylko admin może przyjąć - jak chcesz żeby każdy mógł, usuń te 3 linijki
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("Tylko administracja może przyjąć ticket!", ephemeral=True)
            return

        button.disabled = True
        button.label = f"✅ Przyjęty przez {interaction.user.name}"
        button.style = discord.ButtonStyle.gray
        await interaction.response.edit_message(view=self)
        await interaction.followup.send(f"✅ Ticket został przyjęty przez {interaction.user.mention}! Teraz on się Tobą zajmuje.")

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
