from multiprocessing import context
import os
import asyncio
import logging
from py_compile import main
from click import style
import pandas as pd
import requests_cache
from retry_requests import retry
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler, filters
from telegram.request import HTTPXRequest
import datetime as dt
import requests
import httpx
import math

load_dotenv()
TOKEN = os.getenv("token")

#for logging in terminal to know what is happening in the bot
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

t_latitude = 0.0
t_longitude = 0.0

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculates the straight-line distance in kilometers between two GPS coordinate sets.
    """
    earth_radius = 6371.0  # Radius of the Earth in kilometers

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = (math.sin(dlat / 2) ** 2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * 
         math.sin(dlon / 2) ** 2)
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return earth_radius * c

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    reply_keyboard = [
    [InlineKeyboardButton("Track Expenses 💰", callback_data="track_expenses", style="danger"), InlineKeyboardButton("Track Subscriptions 📄", callback_data="track_subscriptions", style="primary")],
    [InlineKeyboardButton("Set Location 📍", callback_data="set_location", style="danger"), InlineKeyboardButton("Track Habits 📈", callback_data="track_habits", style="primary")],
    [InlineKeyboardButton("Set Reminders ⏰", callback_data="set_reminders", style="danger"), InlineKeyboardButton("Take Notes 📝", callback_data="take_notes", style="primary")],
    [InlineKeyboardButton("Shopping Assistant 🛒", callback_data="enable_shopping_assistant", style="danger"), InlineKeyboardButton("Ticket Prices 🎫", callback_data="check_ticket_prices", style="primary")],
    [InlineKeyboardButton("Weather Assistant 🌤️", callback_data="weather_assistant", style="danger"), InlineKeyboardButton("Feedback/Support 📩", callback_data="feedback_support", style="primary")],
    [InlineKeyboardButton("Done ✅", callback_data="done", style="success")],
    ]
    reply_markup = InlineKeyboardMarkup(reply_keyboard)

    await update.message.reply_text("Select a button to get started", reply_markup=reply_markup)

async def track_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer(text="Please share your location.", show_alert=False)
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the track expenses command. You can track your expenses here.")

async def track_subscriptions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the track subscriptions command. You can track your subscriptions here.")

async def set_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await context.bot.send_message(
        chat_id=query.message.chat_id, 
        text="Please share your location to get started. 📍",
        video="https://imgur.com/gallery/20-nice-wholesome-things-to-brighten-day-vol-354-t4H22k9#oFsbnM3")
   
    
async def locationb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global t_latitude, t_longitude 
    user_location = update.message.location
    t_latitude = user_location.latitude
    t_longitude = user_location.longitude
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Received your coordinates: Latitude: {t_latitude}, Longitude: {t_longitude}.")

async def weather_assistant(update: Update, context: ContextTypes.DEFAULT_TYPE):
    secondary_reply = [
    [InlineKeyboardButton("Live Weather Data", callback_data="live_weather_data", style="danger"), InlineKeyboardButton("2-Hour Forecast", callback_data="two_hour_forecast", style="primary")],
    [InlineKeyboardButton("Set Rain Reminder", callback_data="set_rain_reminder", style="danger"), InlineKeyboardButton("Return", callback_data="return", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(secondary_reply)

    await update.callback_query.edit_message_text("Select a button to continue", reply_markup=reply_markup)

async def two_hour_forecast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="Working on it......")
    if t_latitude == 0.0 and t_longitude == 0.0:
        await query.edit_message_text(text="Please share your location first. Tutorial can be found via the 'Set Location 📍' button!")
        return
    headers = {
        "User-Agent": "Apex1.0_xiangfoo25@gmai.com"
    }
    TWO_HR_FORECAST_url = "https://api-open.data.gov.sg/v2/real-time/api/two-hr-forecast"
    NOMINATE_url = "https://nominatim.openstreetmap.org/reverse?lat=<value>&lon=<value>&<params>"

    try:
            
        async with httpx.AsyncClient() as client:
            response = await client.get(TWO_HR_FORECAST_url)
            response2 = await client.get(NOMINATE_url.replace("<value>", str(t_latitude), 1).replace("<value>", str(t_longitude), 1).replace("<params>", "format=json&addressdetails=1", 1), headers=headers)
            
            if response.status_code != 200:
                await query.edit_message_text(text="❌ Unable to reach Singapore weather servers right now.")
                return

            if response2.status_code != 200:
                await query.edit_message_text(text="❌ Unable to fetch location details.")
                return

        payload = response.json()
        payload2 = response2.json()
        address_block = payload2.get("address", {})
        town_name = address_block.get("suburb") or address_block.get("neighbourhood") or address_block.get("town") 
        data_block = payload.get("data", {})
        stations = data_block.get("stations", [])
        readings = data_block.get("readings", [])

        if not stations or not readings:
                await query.edit_message_text(text="⚠️No weather forecast data available at the moment. Please try again later.")
                return

        closest_station = None
        min_distance = float('inf')
        print(f"DEBUG LOG -> User Lat: {t_latitude}, User Lon: {t_longitude}, Station Count Found: {len(stations)}")
        for station in stations:
            loc = station.get("location", {})
            s_lat = loc.get("latitude")
            s_lon = loc.get("longitude")
            
            if s_lat is not None and s_lon is not None:
                distance = calculate_distance(t_latitude, t_longitude, float(s_lat), float(s_lon))
                if distance < min_distance:
                    min_distance = distance
                    closest_station = station

        target_id = closest_station.get("id")
        target_name = closest_station.get("name")

        latest_reading_block = readings[0] if isinstance(readings, list) else readings
        reading_data_array = latest_reading_block.get("data", [])
        
        rainfall_value = 0.0
        for entry in reading_data_array:
            if entry.get("stationId") == target_id:
                rainfall_value = float(entry.get("value", 0))
                break

        unit = data_block.get("readingUnit", "mm")
        if rainfall_value == 0:
            status_icon, status_desc = "☀️", "Dry (Clear or Cloudy)"
        elif rainfall_value < 1.0:
            status_icon, status_desc = "🌦️", "Light Drizzle"
        elif rainfall_value < 5.0:
            status_icon, status_desc = "🌧️", "Moderate Rain"
        else:
            status_icon, status_desc = "⛈️🚨", "Heavy Torrential Rain"

        valid_period = latest_item.get("validPeriod", {})
        start_period = valid_period.get("start")
        end_period = valid_period.get("end")
        two_hour_period = "Upcoming 2 Hours"
        global two_hour_period_start
        global two_hour_period_end

        if start_period:
            try:
                parsed_start = dt.datetime.fromisoformat(start_period)
                two_hour_period_start = parsed_start.strftime("%d %b %Y, %I:%M %p")
            except Exception:
                await query.edit_message_text(text="⚠️Something went wrong. Please try again.")
                return
  
        if end_period:
            try:
                parsed_end = dt.datetime.fromisoformat(end_period)                                
                two_hour_period_end = parsed_end.strftime("%d %b %Y, %I:%M %p")
            except Exception:
                await query.edit_message_text(text="⚠️Something went wrong. Please try again.")
                return
        
        two_hour_period = f"{two_hour_period_start} - {two_hour_period_end}" 
        
        two_hour_region_weather_summary = (
            f"🇸🇬 *Live Weather Forecast*\n\n"
            f"📍 *Detected District:* {town_name}\n"
            f"📡 *Assigned Station:* {target_name} ({min_distance:.2f} km away)\n"
            f"📊 *Measurement:* {rainfall_value} {unit}\n"
            f"{status_icon} *Condition:* {status_desc}\n\n"
            f"⏰ Date & Time Period: {two_hour_period}\n\n"
            f"*Live data is sourced via NEA Open Data Portal*"
        )
        await query.edit_message_text(text=two_hour_region_weather_summary, parse_mode="Markdown")
    except Exception as e:
        print(f"Exception triggered in weather assistant processing execution: {e}", flush=True)
        await query.answer(text="❌ An error occurred.")

async def live_weather_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await query.edit_message_text(text="Working on it......")
    global t_latitude, t_longitude 
    if t_latitude == 0.0 and t_longitude == 0.0:
        await query.edit_message_text(text="Please share your location first. Tutorial can be found via the 'Set Location 📍' button!")
        return
    headers = {
        "User-Agent": "Apex1.0_xiangfoo25@gmai.com"
    }
    NEA_url = "https://api-open.data.gov.sg/v2/real-time/api/rainfall"
    NOMINATE_url = "https://nominatim.openstreetmap.org/reverse?lat=<value>&lon=<value>&<params>"
    
    try:
        
        async with httpx.AsyncClient() as client:
            response = await client.get(NEA_url)
            response2 = await client.get(TWO_HR_FORECAST_url)
            response3 = await client.get(NOMINATE_url.replace("<value>", str(t_latitude), 1).replace("<value>", str(t_longitude), 1).replace("<params>", "format=json&addressdetails=1", 1), headers=headers)
            
            if response.status_code != 200:
                await query.edit_message_text(text="❌ Unable to reach Singapore weather servers right now.")
                return

            if response2.status_code != 200:
                await query.edit_message_text(text="❌ Unable to fetch location details.")
                return

            if response3.status_code != 200:
                await query.edit_message_text(text="❌ Unable to fetch location details.")
                return

        payload = response.json()
        payload2 = response2.json()
        address_block = payload2.get("address", {})
        town_name = address_block.get("suburb") or address_block.get("neighbourhood") or address_block.get("town") 
        data_block = payload.get("data", {})
        stations = data_block.get("stations", [])
        readings = data_block.get("readings", [])

        if not stations or not readings:
                await query.edit_message_text(text="⚠️No weather forecast data available at the moment. Please try again later.")
                return

        closest_station = None
        min_distance = float('inf')
        print(f"DEBUG LOG -> User Lat: {t_latitude}, User Lon: {t_longitude}, Station Count Found: {len(stations)}")
        for station in stations:
            loc = station.get("location", {})
            s_lat = loc.get("latitude")
            s_lon = loc.get("longitude")
            
            if s_lat is not None and s_lon is not None:
                distance = calculate_distance(t_latitude, t_longitude, float(s_lat), float(s_lon))
                if distance < min_distance:
                    min_distance = distance
                    closest_station = station

        target_id = closest_station.get("id")
        target_name = closest_station.get("name")

        latest_reading_block = readings[0] if isinstance(readings, list) else readings
        reading_data_array = latest_reading_block.get("data", [])
        
        rainfall_value = 0.0
        for entry in reading_data_array:
            if entry.get("stationId") == target_id:
                rainfall_value = float(entry.get("value", 0))
                break

        unit = data_block.get("readingUnit", "mm")
        if rainfall_value == 0:
            status_icon, status_desc = "☀️", "Dry (Clear or Cloudy)"
        elif rainfall_value < 1.0:
            status_icon, status_desc = "🌦️", "Light Drizzle"
        elif rainfall_value < 5.0:
            status_icon, status_desc = "🌧️", "Moderate Rain"
        else:
            status_icon, status_desc = "⛈️🚨", "Heavy Torrential Rain"

        timestamp_iso = latest_reading_block.get("timestamp")
        global formatted_time 
        formatted_time= "Recent update"

        if timestamp_iso:
            try:
                parsed_time = dt.datetime.fromisoformat(timestamp_iso)
                formatted_time = parsed_time.strftime("%d %b %Y, %I:%M %p")
            except Exception:
                await query.edit_message_text(text="⚠️Something went wrong. Please try again.")
                return

        region_weather_summary = (
            f"🇸🇬 *Live Weather Data*\n\n"
            f"📍 *Detected District:* {town_name}\n"
            f"📡 *Assigned Station:* {target_name} ({min_distance:.2f} km away)\n"
            f"📊 *Measurement:* {rainfall_value} {unit} (Past 5 mins)\n"
            f"{status_icon} *Condition:* {status_desc}\n\n"
            f"⏰ Date & Time: {formatted_time}\n\n"
            f"*Live data is sourced via NEA Open Data Portal*"
        )
        await query.edit_message_text(text=region_weather_summary, parse_mode="Markdown")
    except Exception as e:
        print(f"Exception triggered in weather assistant processing execution: {e}", flush=True)
        await query.answer(text="❌ An error occurred.")

async def track_habits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the habits command. You can manage your habits here.")

async def set_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the set reminders command. You can set your reminders here.")    

async def take_notes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the take notes command. You can take notes here.")

async def enable_shopping_assistant(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the enable shopping assistant command. You can enable the shopping assistant here.")

async def check_ticket_prices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the check ticket prices command. You can check ticket prices here.")

async def feedback_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the feedback/support command. You can provide feedback or get support here.")

async def done(update: Update, context: ContextTypes.DEFAULT_TYPE):
     await context.bot.send_message(chat_id=update.effective_chat.id, text="Thank you for using the bot! If you need further assistance, feel free to reach out.")

if __name__ == '__main__':
    custom_request = HTTPXRequest(http_version="1.1")
    application = ApplicationBuilder().token(TOKEN).build()
    start_handler = CommandHandler('start', start)
    application.add_handler(CallbackQueryHandler(track_expenses, pattern="^track_expenses$"))
    application.add_handler(CallbackQueryHandler(track_subscriptions, pattern="^track_subscriptions$"))
    application.add_handler(CallbackQueryHandler(set_location, pattern="^set_location$"))
    application.add_handler(CallbackQueryHandler(track_habits, pattern="^track_habits$"))
    application.add_handler(CallbackQueryHandler(set_reminders, pattern="^set_reminders$"))
    application.add_handler(CallbackQueryHandler(take_notes, pattern="^take_notes$"))
    application.add_handler(CallbackQueryHandler(enable_shopping_assistant, pattern="^enable_shopping_assistant$"))
    application.add_handler(CallbackQueryHandler(check_ticket_prices, pattern="^check_ticket_prices$"))
    application.add_handler(CallbackQueryHandler(weather_assistant, pattern="^weather_assistant$"))
    application.add_handler(CallbackQueryHandler(weather_assistant, pattern="^two_hour_forecast$"))
    application.add_handler(CallbackQueryHandler(weather_assistant, pattern="^set_rain_reminder$"))
    application.add_handler(CallbackQueryHandler(weather_assistant, pattern="^return$"))
    application.add_handler(CallbackQueryHandler(weather_assistant, pattern="^live_weather_data$"))
    application.add_handler(CallbackQueryHandler(feedback_support, pattern="^feedback_support$"))  
    application.add_handler(CallbackQueryHandler(done, pattern="^done$"))
    locationb_handler = MessageHandler(filters.LOCATION, locationb)
    application.add_handler(start_handler)
    application.add_handler(locationb_handler)
    application.run_polling()