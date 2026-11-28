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
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler, ConversationHandler, filters
from telegram.request import HTTPXRequest
import datetime as dt
import requests
import httpx
import math

load_dotenv(override=True)
TOKEN = os.getenv("token")

#for logging in terminal to know what is happening in the bot
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

t_latitude = 0.0
t_longitude = 0.0
weather_remind = 0
weather_hour = 0
weather_minute = 0
weather_second = 0
weather_total_time = 0
weather_hour = 0
remind_hour = 0
reminder_total_time =0
remind_minute=0
remind_second=0
remind_count=0
name_list = []
record_reminder_name, start_recording_hour, start_recording_minute, start_recording_second, end_recording_time, send_reminder, cancel_reminder = range(7)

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
    [InlineKeyboardButton("Weather Assistant 🌤️", callback_data="weather_assistant", style="danger"), InlineKeyboardButton("Track Subscriptions 📄", callback_data="track_subscriptions", style="primary")],
    [InlineKeyboardButton("Set Location 📍", callback_data="set_location", style="danger"), InlineKeyboardButton("Track Habits 📅", callback_data="track_habits", style="primary")],
    [InlineKeyboardButton("Set Reminders ⏰", callback_data="set_reminders", style="danger"), InlineKeyboardButton("Manage Reminders and Habits ⚙️", callback_data="manage_reminders_and_habits", style="primary")],
    [InlineKeyboardButton("Track Stocks News 📈", callback_data="track_stock_news", style="danger"), InlineKeyboardButton("Feedback/Support 📩", callback_data="feedback_support", style="primary")],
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
    [InlineKeyboardButton("Set Rain Reminder", callback_data="set_rain_reminder", style="danger"), InlineKeyboardButton("Return", callback_data="start", style="None")],
    ]
    reply_markup = InlineKeyboardMarkup(secondary_reply)

    await update.callback_query.edit_message_text("Select a button to continue", reply_markup=reply_markup)

async def two_hour_forecast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.edit_message_text(text="Searching for Weather Data......")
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
        area_metadata = data_block.get("area_metadata", [])
        items = data_block.get("items", [])
        if items and len(items) > 0:
            latest_item = items[0]   
            forecasts_list = latest_item.get("forecasts", []) 

        if not area_metadata or not forecasts_list:
                await query.edit_message_text(text="⚠️No weather forecast data available at the moment. Please try again later.")
                return

        closest_area = None
        min_distance = float('inf')
        for area in area_metadata:
            loc = area.get("label_location", {})
            a_lat = loc.get("latitude")
            a_lon = loc.get("longitude")
            
            if a_lat is not None and a_lon is not None:
                distance = calculate_distance(t_latitude, t_longitude, float(a_lat), float(a_lon))
                if distance < min_distance:
                    min_distance = distance
                    closest_area = area
        forecast_string = "Fair"
        target_name = closest_area.get("name")
        for areas in forecasts_list:
            if areas.get("area") == target_name:
                forecast_string = areas.get("forecast")
                break
        if forecast_string in ["Fair", "Fair (Day)", "Fair (Night)"]:
            status_icon, status_desc = "☀️", "Fair / Sunny"
        elif forecast_string in ["Partly Cloudy", "Partly Cloudy (Day)", "Partly Cloudy (Night)"]:
            status_icon, status_desc = "⛅", "Partly Cloudy"
        elif forecast_string in ["Cloudy", "Overcast"]:
            status_icon, status_desc = "☁️", "Cloudy / Overcast"
        elif forecast_string in ["Light Showers", "Light Rain"]:
            status_icon, status_desc = "🌦️", forecast_string
        elif forecast_string == "Passing Showers":
            status_icon, status_desc = "🌦️🍃", "Passing Showers"
        elif forecast_string in ["Showers", "Moderate Rain"]:
            status_icon, status_desc = "🌧️", forecast_string
        elif forecast_string in ["Heavy Showers", "Heavy Rain"]:
            status_icon, status_desc = "📥🌧️", forecast_string
        elif forecast_string == "Thundery Showers":
            status_icon, status_desc = "⛈️", "Thundery Showers"
        elif "Heavy Thundery Showers" in forecast_string:
            status_icon, status_desc = "⛈️🚨", forecast_string
        else:
            status_icon, status_desc = "❓", forecast_string
        
        two_hour_period_start = "N/A"
        two_hour_period_end = "N/A"
        
        valid_period = latest_item.get("valid_period", {})
        start_period = valid_period.get("start")
        end_period = valid_period.get("end")

        if start_period:
            try:
                parsed_start = dt.datetime.fromisoformat(start_period)
                two_hour_period_start = parsed_start.strftime("%d %b %Y, %I:%M %p")
            except Exception:
                pass
  
        if end_period:
            try:
                parsed_end = dt.datetime.fromisoformat(end_period)         
                two_hour_period_end = parsed_end.strftime("%I:%M %p")
            except Exception:
                pass
        
        two_hour_period = f"{two_hour_period_start} to {two_hour_period_end}"

        two_hour_region_weather_summary = (
            f"🇸🇬 *Live Weather Forecast*\n\n"
            f"📍 *Detected District:* {town_name}\n"
            f"📡 *Closest Area:* {target_name} ({min_distance:.2f} km away)\n"
            f"{status_icon} *Condition:* {status_desc}\n\n"
            f"⏰ Date & Time Period: {two_hour_period}\n\n"
            f"*Live data is sourced via NEA Open Data Portal*"
        )
        await query.edit_message_text(text=two_hour_region_weather_summary, parse_mode="Markdown")
    except Exception as e:
        print(f"Exception triggered in weather assistant processing execution: {e}", flush=True)
        await query.answer(text="❌ An error occurred.")

async def live_weather_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(text="Searching for live weather data......", reply_markup=None)
    await asyncio.sleep(2)

    global t_latitude, t_longitude

    if t_latitude == 0.0 and t_longitude == 0.0:
        await query.edit_message_text(
            text="Please share your location first. Tutorial can be found via the 'Set Location 📍' button!"
        )
        return

    headers = {
        "User-Agent": "Apex1.0_xiangfoo25@gmail.com"
    }
    NEA_url = "https://api-open.data.gov.sg/v2/real-time/api/rainfall"
    NOMINATE_url = f"https://nominatim.openstreetmap.org/reverse?lat={t_latitude}&lon={t_longitude}&format=json&addressdetails=1"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(NEA_url)
            response2 = await client.get(NOMINATE_url, headers=headers)

        if response.status_code != 200:
            await query.edit_message_text(text="❌ Unable to reach Singapore weather servers right now.")
            return

        if response2.status_code != 200:
            await query.edit_message_text(text="❌ Unable to fetch location details.")
            return

        payload = response.json()
        payload2 = response2.json()

        address_block = payload2.get("address", {})
        town_name = (
            address_block.get("suburb")
            or address_block.get("neighbourhood")
            or address_block.get("town")
            or address_block.get("city_district")
            or "Singapore"
        )

        data_block = payload.get("data", {})
        stations = data_block.get("stations", [])
        readings = data_block.get("readings", [])

        if not stations or not readings:
            await query.edit_message_text(text="⚠️ No weather forecast data available at the moment. Please try again later.")
            return

        closest_station = None
        min_distance = float("inf")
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
        formatted_time = "Recent update"

        if timestamp_iso:
            try:
                parsed_time = dt.datetime.fromisoformat(timestamp_iso)
                formatted_time = parsed_time.strftime("%d %b %Y, %I:%M %p")
            except Exception:
                await query.edit_message_text(text="⚠️ Something went wrong parsing the time. Please try again.")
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
        print(f"Exception triggered in weather assistant processing execution: {type(e).__name__}: {e}", flush=True)
        await query.edit_message_text(text="❌ An error occurred.")

async def set_rain_reminders(update:Update, context: ContextTypes.DEFAULT_TYPE):
    tertiary_reply = [
    [InlineKeyboardButton("Continue", callback_data="reminder_hours", style="danger"), InlineKeyboardButton("Return", callback_data="weather_assistant", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(tertiary_reply)

    await update.callback_query.edit_message_text("Please select a button", reply_markup=reply_markup)

async def reminder_hours(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await update.callback_query.edit_message_text("Input the number of hours for the reminder.\nFor example, type '3' for a reminder in 3 hours.\n\nNote: You can only set one reminder at a time. Type 'Cancel' to cancel.")
    global weather_remind
    weather_remind = 1

async def set_reminder_hours(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of hours for the reminder.\nFor example, type '3' for a reminder in 3 hours.\n\nNote: You can only set one reminder at a time. Type 'Cancel' to cancel.")
    global remind_count
    remind_count = 1
    
async def reminder_minutes(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of minutes (0-60) for the reminder.\nFor example, type '3' for a reminder in 3 minutes.\n\nNote: You can only set one reminder at a time. Type 'Cancel' to cancel.")
    global weather_remind, remind_count
    weather_remind = 2
    remind_count = 2

async def reminder_seconds(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of seconds (0-60) for the reminder.\nFor example, type '3' for a reminder in 3 seconds.\n\nNote: You can only set one reminder at a time. Type 'Cancel' to cancel.")
    global weather_remind, remind_count
    weather_remind = 3
    remind_count = 3

async def handle_rain_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global weather_remind, weather_hour, weather_minute, weather_second, weather_total_time
    if weather_remind == 1:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            weather_hours = int(user_input)
            if weather_hours >= 0:
                weather_remind =0
                weather_hour = weather_hours
                context.user_data["weather_reminder_hours"] = weather_hour
                weather_total_time = weather_hour * 3600
                await reminder_minutes(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
        elif user_input.lower() == "cancel":
            weather_remind = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
    
    elif weather_remind == 2:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            weather_minutes = int(user_input)
            if weather_minutes >= 0:
                weather_remind =0
                if weather_minutes > 60:
                    x = weather_minutes/60
                    weather_hour += int(x)
                    weather_minute = weather_minutes%60
                    context.user_data["weather_reminder_minutes"] = weather_minute
                    context.user_data["weather_reminder_hours"] = weather_hour
                    weather_total_time += weather_minute * 60
                    await reminder_seconds(update, context)
                else:
                    weather_minute = weather_minutes
                    context.user_data["weather_reminder_minutes"] = weather_minute
                    weather_total_time += weather_minute * 60
                    await reminder_seconds(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
        
        elif user_input.lower() == "cancel":
            weather_remind = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
    
    elif weather_remind == 3: 
        user_input = update.message.text.strip()
        if user_input.isdigit():
            weather_seconds = int(user_input)
            if weather_seconds >= 0:
                weather_remind =0
                if weather_seconds > 60:
                    y = weather_seconds/60
                    weather_minute += int(y)
                    weather_second = weather_seconds%60
                    context.user_data["weather_reminder_minutes"] = weather_minute
                    context.user_data["weather_reminder_seconds"] = weather_second
                    weather_total_time += weather_second
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set a rain reminder in {weather_hour} hour(s), {weather_minute} minute(s) and {weather_second} second(s).")
                    await handle_rain_reminder(update, context)
                    return
                else:
                    weather_second = weather_seconds
                    context.user_data["weather_reminder_seconds"] = weather_second
                    weather_total_time += weather_second
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set a rain reminder in {weather_hour} hour(s), {weather_minute} minute(s) and {weather_second} second(s).")
                    await handle_rain_reminder(update, context)
                    return
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
        elif user_input.lower() == "cancel":
            weather_remind = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
            
async def handle_rain_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if weather_total_time > 0:
        context.job_queue.run_once(
            rain_reminder_callback,
            when=weather_total_time,
            chat_id=update.effective_chat.id,
            data=(t_latitude, t_longitude)
        )
  
async def rain_reminder_callback(context: ContextTypes.DEFAULT_TYPE):
    global weather_hour, weather_minute, weather_second, weather_total_time, reminder_location, reminder_status_icon, reminder_status_desc, reminder_formatted_time
    t_latitude, t_longitude = context.job.data
    chat_id = context.job.chat_id
    headers = {
        "User-Agent": "Apex1.0_xiangfoo25@gmail.com"
    }
    NEA_url = "https://api-open.data.gov.sg/v2/real-time/api/rainfall"
    NOMINATE_url = f"https://nominatim.openstreetmap.org/reverse?lat={t_latitude}&lon={t_longitude}&format=json&addressdetails=1"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(NEA_url)
            response2 = await client.get(NOMINATE_url, headers=headers)

        if response.status_code != 200:
            await query.edit_message_text(text="❌ Unable to reach Singapore weather servers right now.")
            return

        if response2.status_code != 200:
            await query.edit_message_text(text="❌ Unable to fetch location details.")
            return

        payload = response.json()
        payload2 = response2.json()

        address_block = payload2.get("address", {})
        town_name = (
            address_block.get("suburb")
            or address_block.get("neighbourhood")
            or address_block.get("town")
            or address_block.get("city_district")
            or "Singapore"
        )

        data_block = payload.get("data", {})
        stations = data_block.get("stations", [])
        readings = data_block.get("readings", [])

        if not stations or not readings:
            await query.edit_message_text(text="⚠️ No weather forecast data available at the moment. Please try again later.")
            return

        closest_station = None
        min_distance = float("inf")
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
        latest_reading_block = readings[0] if isinstance(readings, list) else readings
        reading_data_array = latest_reading_block.get("data", [])

        rainfall_value = 0.0
        for entry in reading_data_array:
            if entry.get("stationId") == target_id:
                rainfall_value = float(entry.get("value", 0))
                break

        if rainfall_value == 0:
            reminder_status_icon, reminder_status_desc = "☀️", "Dry (Clear or Cloudy)"
        elif rainfall_value < 1.0:
            reminder_status_icon, reminder_status_desc = "🌦️", "Light Drizzle"
        elif rainfall_value < 5.0:
            reminder_status_icon, reminder_status_desc = "🌧️", "Moderate Rain"
        else:
            reminder_status_icon, reminder_status_desc = "⛈️🚨", "Heavy Torrential Rain"

        timestamp_iso = latest_reading_block.get("timestamp")
        reminder_formatted_time = "Recent update"

        if timestamp_iso:
            try:
                parsed_time = dt.datetime.fromisoformat(timestamp_iso)
                reminder_formatted_time = parsed_time.strftime("%d %b %Y, %I:%M %p")
            except Exception:
                await query.edit_message_text(text="⚠️ Something went wrong parsing the time. Please try again.")
                return
            
        if reminder_status_desc == "Moderate Rain" or reminder_status_desc == "Heavy Torrential Rain":
            await context.bot.send_message(
                chat_id=chat_id,
                text=(
                    f"⏰ Reminder: It's been {weather_hour} hour(s), {weather_minute} minute(s) and {weather_second} second(s)!\n\n"
                    f"Selected Location: {town_name}\n"
                    f"Condition: {reminder_status_icon} {reminder_status_desc}\n"
                    f"Date & Time: {reminder_formatted_time}\n"
                    f"*It is highly recommended to bring an umbrella!\n\n"
                    f"*Live data is sourced via NEA Open Data Portal*"
                ),
                parse_mode="Markdown"
            )
            
        else:   
            await context.bot.send_message(
                chat_id=chat_id,
                text=(
                    f"⏰ Reminder: It's been {weather_hour} hour(s), {weather_minute} minute(s) and {weather_second} second(s)!\n\n"
                    f"Selected Location: {town_name}\n"
                    f"Condition: {reminder_status_icon} {reminder_status_desc}\n"
                    f"Date & Time: {reminder_formatted_time}\n\n"
                    f"*Live data is sourced via NEA Open Data Portal*"
                ),
                parse_mode="Markdown"
            )
    except Exception as e:
        print(f"Reminder error: {type(e).__name__}: {e}", flush=True)
        await context.bot.send_message(chat_id=chat_id, text="❌ An error occurred while fetching your weather reminder.")    
    weather_hour = 0
    weather_minute = 0
    weather_second = 0
    weather_total_time = 0
    return    

async def set_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.edit_message_text("Please state the name of the reminder you want to set.\n\nNote: You can only set one reminder at a time. Type 'Cancel' to cancel.")
    return record_reminder_name
    
async def receive_reminders(update:Update, context: ContextTypes.DEFAULT_TYPE)-> int:
    global reminder_position
    reminder_position = len(name_list) + 1
    name_list.append({"position": reminder_position, "name": update.message.text})
    await set_reminder_hours(update, context)
    return start_recording_hour
    
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    global remind_count
    reminder_position = len(name_list)
    name_list.pop(reminder_position-1)
    remind_count = 0
    await update.effective_message.reply_text("Reminder canceled.")
    return ConversationHandler.END

async def handle_reminder_time(update:Update, context: ContextTypes.DEFAULT_TYPE):
    global remind_count, remind_hour, remind_minute, remind_second, reminder_total_time
    if remind_count == 1:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            remind_hours = int(user_input)
            if remind_hours >= 0:
                remind_count =0
                remind_hour = remind_hours
                context.user_data["reminder_hours"] = remind_hour
                reminder_total_time = remind_hour * 3600
                await reminder_minutes(update, context)
                return start_recording_minute
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
        elif user_input.lower() == "cancel":
            await cancel(update, context)
            return cancel_reminder
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
    
    elif remind_count == 2:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            remind_minutes = int(user_input)
            if remind_minutes >= 0:
                remind_count =0
                if remind_minutes > 60:
                    x = remind_minutes/60
                    remind_hour += int(x)
                    remind_minute = remind_minutes%60
                    context.user_data["reminder_minutes"] = remind_minute
                    context.user_data["reminder_hours"] = remind_hour
                    reminder_total_time += remind_minute * 60
                    await reminder_seconds(update, context)
                    return start_recording_second
                else:
                    remind_minute = remind_minutes
                    context.user_data["reminder_minutes"] = remind_minute
                    reminder_total_time += remind_minute * 60
                    await reminder_seconds(update, context)
                    return start_recording_second
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
        elif user_input.lower() == "cancel":
            await cancel(update, context)
            return cancel_reminder
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
    
    elif remind_count == 3: 
        user_input = update.message.text.strip()
        if user_input.isdigit():
            remind_seconds = int(user_input)
            if remind_seconds >= 0:
                remind_count =0
                if remind_seconds > 60:
                    y = remind_seconds/60
                    remind_minute += int(y)
                    remind_second = remind_seconds%60
                    context.user_data["reminder_minutes"] = remind_minute
                    context.user_data["reminder_seconds"] = remind_second
                    reminder_total_time += remind_second
                    reminder_name = name_list[reminder_position-1]["name"]
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set Reminder: {reminder_name}\n\nin {remind_hour} hour(s), {remind_minute} minute(s) and {remind_second} second(s).")
                    await handle_reminder(update, context)
                    return end_recording_time
                else:
                    remind_second = remind_seconds
                    context.user_data["reminder_seconds"] = remind_second
                    reminder_total_time += remind_second
                    reminder_name = name_list[reminder_position-1]["name"]
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set Reminder: {reminder_name}\nin {remind_hour} hour(s), {remind_minute} minute(s) and {remind_second} second(s).")
                    await handle_reminder(update, context)
                    return end_recording_time
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")
        if user_input.lower() == "cancel":
            await cancel(update, context)
            return cancel_reminder
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater than 0.")

async def handle_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if reminder_total_time > 0:
        context.job_queue.run_once(
            finish_reminder,
            when=reminder_total_time,
            chat_id=update.effective_chat.id,
        )
        return send_reminder
    
async def finish_reminder(context:ContextTypes.DEFAULT_TYPE):
    global remind_hour, remind_minute, remind_second, reminder_total_time, reminder_position
    chat_id = context.job.chat_id
    reminder_name = name_list[reminder_position-1]["name"]
    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            f"*⏰ Reminder Name: {reminder_name}\n\n*"
            f"Time Passed: {remind_hour} hour(s), {remind_minute} minute(s) and {remind_second} second(s)."
        ),
        parse_mode="Markdown"
    )
    name_list.pop(reminder_position-1)
    return ConversationHandler.END

async def manage_reminders_and_habits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    secondary_reply = [
    [InlineKeyboardButton("Edit Name (For Non-Rain Reminders and Habits)", callback_data="edit_name", style="danger"), InlineKeyboardButton("Edit Duration and Intervals", callback_data="edit_duration_and_interval", style="primary")],
    [InlineKeyboardButton("Edit Location (For Rain Reminders)", callback_data="edit_location", style="danger"), InlineKeyboardButton("Delete Reminders and Habits", callback_data="delete_reminder_and_habit", style="primary")],
    [InlineKeyboardButton("Return", callback_data="start", style="None")],
    ]
    reply_markup = InlineKeyboardMarkup(secondary_reply)

    await update.callback_query.edit_message_text("Select a button to continue", reply_markup=reply_markup)

async def edit_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the habits command. You can manage your habits here.")

async def edit_duration_and_interval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the habits command. You can manage your habits here.")

async def edit_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the habits command. You can manage your habits here.")

async def delete_reminder_and_habit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the habits command. You can manage your habits here.")

async def track_habits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.edit_message_text("Please state the name of the habit you want to set.\n\nNote: You can only set one habit at a time. Type 'Cancel' to cancel.")
    return record_reminder_name

async def feedback_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text="This is the feedback/support command. You can provide feedback or get support here.")

async def done(update: Update, context: ContextTypes.DEFAULT_TYPE):
     await context.bot.send_message(chat_id=update.effective_chat.id, text="Thank you for using the bot! If you need further assistance, feel free to reach out.")

if __name__ == '__main__':
    custom_request = HTTPXRequest(http_version="1.1")
    application = ApplicationBuilder().token(TOKEN).build()
    start_handler = CommandHandler('start', start)
    
    reminder_conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(set_reminders, pattern="^set_reminders$")
        ],
        states={
            record_reminder_name: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_reminders)
            ],
            start_recording_hour: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reminder_time)
            ],
            start_recording_minute: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reminder_time)
            ],
            start_recording_second: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reminder_time)
            ],
            end_recording_time: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reminder_time)
            ],
            send_reminder: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reminder)
            ],
            cancel_reminder: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reminder_time)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True
    )
    application.add_handler(reminder_conv_handler)
    
    application.add_handler(CallbackQueryHandler(track_expenses, pattern="^track_expenses$"))
    application.add_handler(CallbackQueryHandler(track_subscriptions, pattern="^track_subscriptions$"))
    application.add_handler(CallbackQueryHandler(set_location, pattern="^set_location$"))
    application.add_handler(CallbackQueryHandler(track_habits, pattern="^track_habits$"))
    application.add_handler(CallbackQueryHandler(set_reminders, pattern="^set_reminders$"))
    application.add_handler(CallbackQueryHandler(weather_assistant, pattern="^weather_assistant$"))
    application.add_handler(CallbackQueryHandler(two_hour_forecast, pattern="^two_hour_forecast$"))
    application.add_handler(CallbackQueryHandler(set_rain_reminders, pattern="^set_rain_reminder$"))
    application.add_handler(CallbackQueryHandler(live_weather_data, pattern="^live_weather_data$"))
    application.add_handler(CallbackQueryHandler(feedback_support, pattern="^feedback_support$"))  
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_rain_time))
    application.add_handler(CallbackQueryHandler(reminder_hours, pattern="^reminder_hours$"))
    application.add_handler(CallbackQueryHandler(reminder_minutes, pattern="^reminder_minutes$"))
    application.add_handler(CallbackQueryHandler(reminder_seconds, pattern="^reminder_seconds$"))     
    application.add_handler(CallbackQueryHandler(handle_rain_reminder, pattern="^handle_rain_reminder$"))
    application.add_handler(CallbackQueryHandler(rain_reminder_callback, pattern="^rain_reminder_callback$"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reminder_time))
    application.add_handler(CallbackQueryHandler(handle_reminder, pattern="^handle_reminder$"))
    application.add_handler(CallbackQueryHandler(finish_reminder, pattern="^finish_reminder$"))
    application.add_handler(CallbackQueryHandler(done, pattern="^done$"))
    locationb_handler = MessageHandler(filters.LOCATION, locationb)
    application.add_handler(start_handler)
    application.add_handler(locationb_handler)
    application.run_polling()