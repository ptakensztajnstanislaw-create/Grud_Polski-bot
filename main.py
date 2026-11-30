from flask import Flask
import threading

app = Flask(__name__)
@app.route('/')
def home():
  return "Bot dziala!"
  def run_web():
  app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_web, daemon=True).start()
import discord 
from discord.ext import commands
import os

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!",intents=intents)
@bot.event
async def on_ready():
  print("Bot dziala!")
  
@bot.command()
async def ping(ctx):
  await ctx.send("pong!")
bot.run(os.getenv("DISCORD_TOKEN"))
