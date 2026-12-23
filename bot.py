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
habit_count = habit_name = habit_hour = location_count = location_text = location_hand = habit_minute = habit_second = habit_total_time = weather_remind = weather_hour = weather_minute = weather_second = weather_total_time = weather_hour = remind_count = reminder_total_time = remind_hour = remind_minute = remind_second = manage_count = regular_reminder_count = habit_count = edit_habit_count = weather_reminder_count = 0
reminder_name = habit_name = None
SGT = dt.timezone(dt.timedelta(hours=8), "SGT")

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

def reset_states():
    global habit_count, location_count, location_text, location_hand, weather_remind, remind_count, manage_count, regular_reminder_count, edit_habit_count, weather_reminder_count
    habit_count = location_count = location_text = location_hand = 0
    weather_remind = remind_count = manage_count = 0
    regular_reminder_count = edit_habit_count = weather_reminder_count = 0

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    reset_states()
    reply_keyboard = [
    [InlineKeyboardButton("Weather Assistant 🌤️", callback_data="weather_assistant", style="danger"), InlineKeyboardButton("Set Reminders ⏰", callback_data="set_reminders", style="primary")],
    [InlineKeyboardButton("Set Location 📍", callback_data="set_location", style="danger"), InlineKeyboardButton("Track Habits 📅", callback_data="track_habits", style="primary")],
    [InlineKeyboardButton("Manage Reminders and Habits ⚙️", callback_data="manage_reminders_and_habits", style="danger"), InlineKeyboardButton("Done ✅", callback_data="done", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(reply_keyboard)

    await update.message.reply_text("Select a button to get started", reply_markup=reply_markup)

async def return_to_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    reset_states()
    reply_keyboard = [
    [InlineKeyboardButton("Weather Assistant 🌤️", callback_data="weather_assistant", style="danger"), InlineKeyboardButton("Set Reminders ⏰", callback_data="set_reminders", style="primary")],
    [InlineKeyboardButton("Set Location 📍", callback_data="set_location", style="danger"), InlineKeyboardButton("Track Habits 📅", callback_data="track_habits", style="primary")],
    [InlineKeyboardButton("Manage Reminders and Habits ⚙️", callback_data="manage_reminders_and_habits", style="danger"), InlineKeyboardButton("Done ✅", callback_data="done", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(reply_keyboard)

    await update.callback_query.edit_message_text("Select a button to get started", reply_markup=reply_markup)
    
async def set_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global location_count, location_hand, location_text
    query = update.callback_query
    await query.answer()
    await context.bot.send_video(
        chat_id=query.message.chat_id, 
        video = "BAACAgUAAxkBAAIKlWseWKj6PI67kr-Mc-1z_cusm-JIAAJEJQACrz7xVOeigTUQDBV9PQQ",
        caption="📍 Please share your location to get started.\n Tutorial can be found below.\n Input 'cancel' to cancel this process.",
        )
    location_count = 1
    location_hand = 1
    location_text = 1

async def locationb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global t_latitude, t_longitude, location_count, location_text, location_hand
    user_location = update.message.location
    if location_count == 1:
        t_latitude = user_location.latitude
        t_longitude = user_location.longitude
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Received your coordinates: Latitude: {t_latitude}, Longitude: {t_longitude}.")
        location_count = location_text = location_hand = 0

async def weather_assistant(update: Update, context: ContextTypes.DEFAULT_TYPE):
    secondary_reply = [
    [InlineKeyboardButton("Live Weather Data", callback_data="live_weather_data", style="danger"), InlineKeyboardButton("2-Hour Forecast", callback_data="two_hour_forecast", style="primary")],
    [InlineKeyboardButton("Set Rain Reminder", callback_data="set_rain_reminders", style="danger"), InlineKeyboardButton("Return", callback_data="return_to_start", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(secondary_reply)

    await update.callback_query.edit_message_text("Select a button to continue", reply_markup=reply_markup)

async def two_hour_forecast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.edit_message_text(text="Searching for Weather Data......")
    await asyncio.sleep(1)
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
            f"🇸🇬 *2H-Weather Forecast*\n\n"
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
    await asyncio.sleep(1)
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

        if rainfall_value < 0.5:
            status_icon, status_desc = "☀️/🌦️", "Clear/Light Drizzle"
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
            f"*Live data sourced from NEA Open Data Portal.\nCheck the 2-Hour Forecast for upcoming weather changes.*"
        )
        await query.edit_message_text(text=region_weather_summary, parse_mode="Markdown")

    except Exception as e:
        print(f"Exception triggered in weather assistant processing execution: {type(e).__name__}: {e}", flush=True)
        await query.edit_message_text(text="❌ An error occurred.")

async def set_rain_reminders(update:Update, context: ContextTypes.DEFAULT_TYPE):
    tertiary_reply = [
    [InlineKeyboardButton("Continue", callback_data="weather_reminder_hours", style="danger"), InlineKeyboardButton("Return", callback_data="weather_assistant", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(tertiary_reply)

    await update.callback_query.edit_message_text("Please select a button", reply_markup=reply_markup)

async def weather_reminder_hours(update:Update, context:ContextTypes.DEFAULT_TYPE):
    if t_latitude == 0.0 and t_longitude == 0.0:
        await update.callback_query.edit_message_text(
            text="Please share your location first. Tutorial can be found via the 'Set Location 📍' button!"
        )
        return
    else:
        await update.callback_query.edit_message_text("Input the number of hours for the reminder.\nFor example, type '3' for a reminder in 3 hours.\n\nType 'Cancel' to cancel.")
        global weather_remind
        weather_remind = 1
        
async def set_reminder_hours(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of hours for the reminder.\nFor example, type '3' for a reminder in 3 hours.\n\nType 'Cancel' to cancel.")
    global remind_count
    remind_count = 1

async def set_habit_hours(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of hours for the Habit Reminder.\nFor example, type '3' for a reminder every 3 hours.\n\nType 'Cancel' to cancel.")
    global habit_count
    habit_count = 1

async def weather_reminder_minutes(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of minutes (0-60) for the reminder.\nFor example, type '3' for a reminder in 3 minutes.\n\nType 'Cancel' to cancel.")
    global weather_remind
    weather_remind = 2

async def set_reminder_minutes(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of minutes (0-60) for the reminder.\nFor example, type '3' for a reminder in 3 minutes.\n\nType 'Cancel' to cancel.")
    global remind_count
    remind_count = 2

async def set_habit_minutes(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of minutes (0-60) for the Habit Reminder.\nFor example, type '3' for a reminder every 3 minutes.\n\nType 'Cancel' to cancel.")
    global habit_count
    habit_count = 2
    
async def weather_reminder_seconds(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of seconds (0-60) for the reminder.\nFor example, type '3' for a reminder in 3 seconds.\n\n Type 'Cancel' to cancel.")
    global weather_remind
    weather_remind = 3

async def set_reminder_seconds(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of seconds (0-60) for the reminder.\nFor example, type '3' for a reminder in 3 seconds.\n\nNote: Type 'Cancel' to cancel.")
    global remind_count
    remind_count = 3

async def set_habit_seconds(update:Update, context:ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Input the number of seconds (0-60) for the Habit reminder.\nFor example, type '3' for a reminder every 3 seconds.\n\nNote: Type 'Cancel' to cancel.")
    global habit_count
    habit_count = 3

async def handle_all_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
  global weather_remind, remind_count, location_text, location_hand, location_count
  if regular_reminder_count == 1:
      await edit_regular_name(update, context)
  elif location_text == 1:
       location_count = location_hand = location_text = 0
       await context.bot.send_message(chat_id = update.effective_chat.id, text = "Canceled.")
  elif regular_reminder_count == 2:
      await edit_regular_duration(update, context)
  elif regular_reminder_count == 3:
      await delete_regular_reminder(update, context)
  elif weather_reminder_count == 2:
      await edit_weather_duration(update, context)
  elif weather_reminder_count == 3:
      await delete_weather_reminder(update, context)
  elif weather_reminder_count == 1:
      await edit_location(update, context)
  elif edit_habit_count == 1:
      await edit_habit_name(update, context)
  elif edit_habit_count == 2:
      await edit_intervals(update, context)
  elif edit_habit_count == 3:
      await delete_habits(update, context)
  elif weather_remind != 0:
      await handle_rain_time(update, context)
  elif remind_count != 0:
      await handle_reminder_time(update, context)
  elif manage_count !=0:
      await handle_manage_reminders(update, context)
  elif habit_count !=0:
      await handle_habit_time(update, context)

async def location_handler (update: Update, context: ContextTypes.DEFAULT_TYPE):
    if location_hand == 1:
        await locationb(update, context)
    elif location_hand == 2:
        await edit_location(update,context)

async def track_habits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global habit_count
    await update.callback_query.edit_message_text("Please state the name of the habit you want to set.\n\nType 'Cancel' to cancel.")
    habit_count = 4

async def handle_habit_time(update:Update, context: ContextTypes.DEFAULT_TYPE):
    global habit_count, habit_name, habit_hour, habit_minute, habit_second,habit_total_time
    if "habit_timings" not in context.user_data:
        context.user_data["habit_timings"] = []
    if habit_count == 4:
        user_input = update.message.text
        if user_input.lower() == "cancel":
            habit_count = habit_hour = habit_minute = habit_second = habit_total_time = 0
            habit_name = None
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Canceled.")
        else: 
            habit_name = user_input
            habit_count = 0
            await set_habit_hours(update, context)
    elif habit_count == 1:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            habit_hours = int(user_input)
            if habit_hours >= 0:
                habit_count =0
                habit_hour = habit_hours
                habit_total_time = habit_hour * 3600
                await set_habit_minutes(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
        elif user_input.lower() == "cancel":
            habit_count = habit_hour = habit_minute = habit_second = habit_total_time = 0
            habit_name = None
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
    
    elif habit_count == 2:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            habit_minutes = int(user_input)
            if habit_minutes >= 0:
                habit_count =0
                if habit_minutes >= 60:
                    x = habit_minutes/60
                    habit_hour += int(x)
                    habit_minute = habit_minutes%60
                    habit_total_time += habit_minute * 60 + int(x) *3600
                    await set_habit_seconds(update, context)
                else:
                    habit_minute = habit_minutes
                    habit_total_time += habit_minute * 60
                    await set_habit_seconds(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
        elif user_input.lower() == "cancel":
            habit_count = habit_hour = habit_minute = habit_second = habit_total_time = 0
            habit_name = None
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")

    elif habit_count == 3:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            habit_seconds = int(user_input)
            if habit_seconds >= 0:
                habit_count =0
                if habit_seconds >= 60:
                    y = habit_seconds/60
                    habit_minute += int(y)
                    if habit_minute >= 60:
                        z = habit_minute/60
                        habit_hour += int(z)
                        habit_minute = habit_minute%60
                    habit_second = habit_seconds%60
                    habit_total_time += habit_second + int(y) * 60
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set Habit: {habit_name}\n\nEvery {habit_hour} hour(s), {habit_minute} minute(s) and {habit_second} second(s).")
                    await handle_habit(update, context)
                else:
                    habit_second = habit_seconds
                    habit_total_time += habit_second
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set Habit: {habit_name}\nEvery {habit_hour} hour(s), {habit_minute} minute(s) and {habit_second} second(s).")
                    await handle_habit(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
        elif user_input.lower() == "cancel":
            habit_count = habit_hour = habit_minute = habit_second = habit_total_time = 0
            habit_name = None
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Canceled.")

async def handle_rain_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global weather_remind, weather_hour, weather_minute, weather_second, weather_total_time
    if "weather_timings" not in context.user_data:
        context.user_data["weather_timings"] = []
    if weather_remind == 1:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            weather_hours = int(user_input)
            if weather_hours >= 0:
                weather_remind =0
                weather_hour = weather_hours
                weather_total_time = weather_hour * 3600
                await weather_reminder_minutes(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
        elif user_input.lower() == "cancel":
            weather_remind = weather_hour = weather_minute = weather_second = weather_total_time = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
    
    elif weather_remind == 2:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            weather_minutes = int(user_input)
            if weather_minutes >= 0:
                weather_remind =0
                if weather_minutes >= 60:
                    x = weather_minutes/60
                    weather_hour += int(x)
                    weather_minute = weather_minutes%60
                    weather_total_time += weather_minute * 60 + int(x) * 3600
                    await weather_reminder_seconds(update, context)
                else:
                    weather_minute = weather_minutes
                    weather_total_time += weather_minute * 60
                    await weather_reminder_seconds(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")        
        elif user_input.lower() == "cancel":
            weather_remind = weather_hour = weather_minute = weather_second = weather_total_time = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
    
    elif weather_remind == 3: 
        user_input = update.message.text.strip()
        if user_input.isdigit():
            weather_seconds = int(user_input)
            if weather_seconds >= 0:
                weather_remind =0
                if weather_seconds >= 60:
                    y = weather_seconds/60
                    weather_minute += int(y)
                    if weather_minute >= 60:
                        z = weather_minute/60
                        weather_hour += int(z)
                        weather_minute = weather_minute%60
                    weather_second = weather_seconds%60
                    weather_total_time += weather_second + int(y) * 60
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set a rain reminder in {weather_hour} hour(s), {weather_minute} minute(s) and {weather_second} second(s).")
                    await handle_rain_reminder(update, context) 
                else:
                    weather_second = weather_seconds
                    weather_total_time += weather_second
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set a rain reminder in {weather_hour} hour(s), {weather_minute} minute(s) and {weather_second} second(s).")
                    await handle_rain_reminder(update, context) 
                    return
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
        elif user_input.lower() == "cancel":
            weather_remind = weather_hour = weather_minute = weather_second = weather_total_time = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")

async def handle_rain_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global weather_hour, weather_minute, weather_second, weather_total_time
    chat_id = update.effective_chat.id
    headers = {
        "User-Agent": "Apex1.0_xiangfoo25@gmail.com"
    }
    NOMINATE_url = f"https://nominatim.openstreetmap.org/reverse?lat={t_latitude}&lon={t_longitude}&format=json&addressdetails=1"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(NOMINATE_url, headers=headers)
        if response.status_code != 200:
            await context.bot.send_message(chat_id=chat_id, text="❌ Unable to fetch location details.")
            weather_hour = weather_minute = weather_second = weather_total_time = 0
            return
        payload = response.json()
        address_block = payload.get("address", {})
        town_name = (
            address_block.get("suburb")
            or address_block.get("neighbourhood")
            or address_block.get("town")
            or address_block.get("city_district")
            or "Singapore"
        )
    except Exception as e:
        print(f"Reminder error: {type(e).__name__}: {e}", flush=True)
        weather_hour = weather_minute = weather_second = weather_total_time = 0

    user_id = update.effective_user.id
    time_now = dt.datetime.now(SGT)
    time_till_end = dt.timedelta(seconds=weather_total_time)
    time_end = time_now + time_till_end
    timestamp = int(time_now.timestamp())
    weather_id = f"{user_id}.{timestamp}.{t_longitude}.{t_latitude}.{weather_total_time}"
    if "active_weather_reminders" not in context.user_data:
        context.user_data["active_weather_reminders"] = []    
    context.user_data["active_weather_reminders"].append({
        "id": weather_id,
        "time_start": time_now,
        "time_end": time_end,
        "duration": weather_total_time,
        "town_name":town_name,
        "latitude": t_latitude,
        "longitude": t_longitude
    })

    context.user_data["weather_timings"].append({
        "id": weather_id,
        "hour(s)": weather_hour,
        "minute(s)": weather_minute,
        "second(s)": weather_second,
        "latitude": t_latitude,
        "longitude": t_longitude,
        "weather_total_time": weather_total_time
    })

    if weather_total_time > 0:
        context.job_queue.run_once(
            rain_reminder_callback,
            when=weather_total_time,
            name = weather_id,
            chat_id=update.effective_chat.id,
            user_id= user_id,
            data=(t_latitude, t_longitude, weather_id)
        )
    weather_hour = weather_minute = weather_second = weather_total_time = 0
    
async def rain_reminder_callback(context: ContextTypes.DEFAULT_TYPE):
    global weather_hour, weather_minute, weather_second, weather_total_time, reminder_location, reminder_status_icon, reminder_status_desc, reminder_formatted_time
    t_latitude, t_longitude, weather_id = context.job.data
    chat_id = context.job.chat_id
    headers = {
        "User-Agent": "Apex1.0_xiangfoo25@gmail.com"
    }
    NEA_url = "https://api-open.data.gov.sg/v2/real-time/api/rainfall"
    TWO_HR_FORECAST_url = "https://api-open.data.gov.sg/v2/real-time/api/two-hr-forecast"
    NOMINATE_url = f"https://nominatim.openstreetmap.org/reverse?lat={t_latitude}&lon={t_longitude}&format=json&addressdetails=1"

    try:
        for x in context.user_data["weather_timings"]:
            if x.get("latitude") == t_latitude and x.get("longitude") == t_longitude and x.get("id") == weather_id:
                weather_hour = x.get("hour(s)")
                weather_minute = x.get("minute(s)")
                weather_second = x.get("second(s)")
                break
            
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(NEA_url)
            response2 = await client.get(NOMINATE_url, headers=headers)
            response3 = await client.get(TWO_HR_FORECAST_url)
            
        if response.status_code != 200:
            await context.bot.send_message(chat_id=chat_id, text="❌ Unable to reach Singapore weather servers right now.")
            return

        if response2.status_code != 200:
            await context.bot.send_message(chat_id=chat_id, text="❌ Unable to fetch location details.")
            return

        if response3.status_code != 200:
            await context.bot.send_message(chat_id=chat_id, text="❌ Unable to reach Singapore weather servers right now.")
            return
        
        payload = response.json()
        payload2 = response2.json()
        payload3 = response3.json()

        data_block_2 = payload3.get("data", {})
        area_metadata = data_block_2.get("area_metadata", [])
        items = data_block_2.get("items", [])
        if items and len(items) > 0:
            latest_item = items[0]   
            forecasts_list = latest_item.get("forecasts", []) 

        if not area_metadata or not forecasts_list:
                await context.bot.send_message(chat_id=chat_id, text="⚠️No weather forecast data available at the moment. Please try again later.")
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
        elif forecast_string in ["Passing Showers"]:
            status_icon, status_desc = "🌦️🍃", 
        elif forecast_string in ["Showers", "Moderate Rain"]:
            status_icon, status_desc = "🌧️", forecast_string
        elif forecast_string in ["Heavy Showers", "Heavy Rain"]:
            status_icon, status_desc = "📥🌧️", forecast_string
        elif forecast_string in "Thundery Showers":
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
            await context.bot.send_message(chat_id=chat_id, text="⚠️ No weather forecast data available at the moment. Please try again later.")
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

        if rainfall_value < 0.5:
            reminder_status_icon, reminder_status_desc = "☀️/🌦️", "Clear/Light Drizzle"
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
                await context.bot.send_message(chat_id=chat_id, text="⚠️ Something went wrong parsing the time. Please try again.")
                return
        
        rainy_forecasts = {
            "Light Showers", "Light Rain", "Passing Showers", "Showers", "Heavy Torrential Rain",
            "Moderate Rain", "Heavy Showers", "Heavy Rain", "Thundery Showers", "Heavy Thundery Showers"
        }

        if status_desc in rainy_forecasts or reminder_status_desc in rainy_forecasts:
            umbrella_message = "*It is STRONGLY recommended to bring an umbrella!*"
        else:
            umbrella_message = "*It is always recommended to bring an umbrella!*"

        await context.bot.send_message(
            chat_id=chat_id,
            text=(
                f"⏰ Reminder: It's been {weather_hour} hour(s), {weather_minute} minute(s) and {weather_second} second(s)!\n\n"
                f"Nearest Location: {town_name}\n"
                f"{reminder_status_icon} Live Condition: {reminder_status_desc}\n"
                f"Date & Time: {reminder_formatted_time}\n\n"
                f"2 Hour Forecast:\n"
                f"{status_icon} *Condition:* {status_desc}\n"
                f"⏰ Forecasted Date & Time Period: {two_hour_period}\n\n"
                f"{umbrella_message}\n\n"
                f"*Live data sourced from NEA Open Data Portal.*"
            ),
            parse_mode="Markdown"
        )
        for x in context.user_data["active_weather_reminders"]:
            if x.get("id") == weather_id:
                context.user_data["active_weather_reminders"].remove(x)
                break
        for x in context.user_data["weather_timings"]:
            if x.get("id")== weather_id:
                context.user_data["weather_timings"].remove(x)
                break        
    except Exception as e:
        print(f"Reminder error: {type(e).__name__}: {e}", flush=True)
        await context.bot.send_message(chat_id=chat_id, text="❌ An error occurred while fetching your weather reminder.") 
    return    

async def view_weather_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global manage_count
    query = update.callback_query
    if "active_weather_reminders" not in context.user_data:
        await query.edit_message_text(text="Please set a rain reminder first to begin!")
    elif not context.user_data["active_weather_reminders"]:
        await query.edit_message_text(text="Please set a rain reminder first to begin!")
    else:
        message = "🌦️ *Active Rain Reminders:*\n\n"
        time_now = dt.datetime.now(SGT)
        for x in context.user_data["active_weather_reminders"]:
            hour = minute = second = 0
            weather_id = x.get("id")
            time_start = x.get("time_start")
            time_end = x.get("time_end")
            duration_left = time_end-time_now
            total_time = int(duration_left.total_seconds())
            town_name = x.get("town_name")
            x1 = total_time//3600
            x2 = total_time%3600
            y = x2//60
            z = x2%60
            hour += x1 
            minute += y
            second += z

            message += (
                f"Id: `{weather_id}`\n"
                f"Town Name: {town_name}\n"
                f"Start Time: {time_start}\n"
                f"End Time: {time_end}\n"
                f"Duration left: {hour} Hour(s), {minute} Minute(s), {second} Second(s)\n\n"
            )
        message2 = "Copy and send the Id of the weather reminder you want to manage."
        manage_count = 2
        await query.edit_message_text(text=message+message2, parse_mode = "Markdown")
        
async def set_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    global remind_count
    await update.callback_query.edit_message_text("Please state the name of the reminder you want to set.\n\nType 'Cancel' to cancel.")
    remind_count = 4

async def handle_reminder_time(update:Update, context: ContextTypes.DEFAULT_TYPE):
    global remind_count, reminder_name, remind_hour, remind_minute,remind_second,reminder_total_time
    if "reminder_timings" not in context.user_data:
        context.user_data["reminder_timings"] = []
    if "reminder_total_time" not in context.user_data:
        context.user_data["reminder_total_time"] = []
    if remind_count == 4:
        user_input = update.message.text
        if user_input.lower() == "cancel":
            remind_count = reminder_name = remind_hour = remind_minute = remind_second = reminder_total_time = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder Canceled.")
        else: 
            reminder_name = user_input
            remind_count = 0
            await set_reminder_hours(update, context)
    
    elif remind_count == 1:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            remind_hours = int(user_input)
            
        elif user_input.lower() == "cancel":
            remind_count = reminder_name = remind_hour = remind_minute = remind_second = reminder_total_time = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder Canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
    
    elif remind_count == 2:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            remind_minutes = int(user_input)
            if remind_minutes >= 0:
                remind_count =0
                if remind_minutes >= 60:
                    x = remind_minutes/60
                    remind_hour += int(x)
                    remind_minute = remind_minutes%60
                    reminder_total_time += remind_minute * 60 + int(x) *3600
                    await set_reminder_seconds(update, context)
                else:
                    remind_minute = remind_minutes
                    reminder_total_time += remind_minute * 60
                    await set_reminder_seconds(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
        elif user_input.lower() == "cancel":
            remind_count = reminder_name = remind_hour = remind_minute = remind_second = reminder_total_time = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder Canceled.")
        else:
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")

    elif remind_count == 3:
        user_input = update.message.text.strip()
        if user_input.isdigit():
            remind_seconds = int(user_input)
            if remind_seconds >= 0:
                remind_count =0
                if remind_seconds >= 60:
                    y = remind_seconds/60
                    remind_minute += int(y)
                    if remind_minute >= 60:
                        a = remind_minute/60
                        remind_hour += int(a)
                        remind_minute = remind_minute%60
                    remind_second = remind_seconds%60
                    reminder_total_time += remind_second + int(y) * 60
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set Reminder: {reminder_name}\n\nin {remind_hour} hour(s), {remind_minute} minute(s) and {remind_second} second(s).")
                    await handle_reminder(update, context)
                else:
                    remind_second = remind_seconds
                    reminder_total_time += remind_second
                    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Set Reminder: {reminder_name}\nin {remind_hour} hour(s), {remind_minute} minute(s) and {remind_second} second(s).")
                    await handle_reminder(update, context)
            else:
                await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
        elif user_input.lower() == "cancel":
            remind_count = reminder_name = remind_hour = remind_minute = remind_second = reminder_total_time = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Reminder Canceled.")
        
async def handle_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global reminder_name, reminder_total_time, remind_hour, remind_minute, remind_second
    user_id = update.effective_user.id
    time_now = dt.datetime.now(SGT)
    time_till_end = dt.timedelta(seconds=reminder_total_time)
    time_end = time_now + time_till_end
    timestamp = int(time_now.timestamp())
    reminder_id = f"{user_id}.{reminder_name}.{timestamp}"
    if "active_reminders" not in context.user_data:
        context.user_data["active_reminders"] = []    
    context.user_data["active_reminders"].append({
        "id": reminder_id,
        "name": reminder_name,
        "time_start": time_now,
        "time_end": time_end,
        "duration": reminder_total_time
    })
    context.user_data["reminder_total_time"].append({
        "id": reminder_id,
        "reminder_total_time": reminder_total_time,
        })
    context.user_data["reminder_timings"].append({
        "id": reminder_id,
        "hour(s)": remind_hour,
        "minute(s)": remind_minute,
        "second(s)": remind_second
    })
    if reminder_total_time > 0:
        context.job_queue.run_once(
            finish_reminder,
            name = reminder_id,
            when=reminder_total_time,
            chat_id=update.effective_chat.id,
            user_id=user_id,
            data=reminder_total_time
        )
    remind_hour = remind_second = remind_minute = reminder_total_time = 0 
    reminder_name = None

async def handle_habit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global habit_name, habit_total_time, habit_hour, habit_minute, habit_second
    user_id = update.effective_user.id
    time_now = dt.datetime.now(SGT)
    timestamp = int(time_now.timestamp())
    habit_id = f"{user_id}.{habit_name}.{timestamp}"
    if "active_habits" not in context.user_data:
        context.user_data["active_habits"] = []    
    context.user_data["active_habits"].append({
        "id": habit_id,
        "name": habit_name,
        "time_start": time_now,
        "interval(s)": habit_total_time
    })
    context.user_data["habit_timings"].append({
        "id": habit_id,
        "interval(s)": habit_total_time,
        "hour(s)": habit_hour,
        "minute(s)": habit_minute,
        "second(s)": habit_second
    })
    if habit_total_time > 0:
        context.job_queue.run_custom(
            finish_habit,
            job_kwargs={
                "trigger": "interval",
                "seconds": habit_total_time,
            },
            name = habit_id,
            chat_id=update.effective_chat.id,
            user_id=user_id,
            data=habit_total_time
        )
    habit_total_time = habit_hour = habit_minute = habit_second = 0
    habit_name = None
    
async def finish_reminder(context:ContextTypes.DEFAULT_TYPE):
    global reminder_name, reminder_total_time, remind_hour, remind_minute, remind_second
    chat_id = context.job.chat_id
    reminder_id = context.job.name
    reminder_total_time = context.job.data
    for x in context.user_data["active_reminders"] :
        if x.get("id") == reminder_id:
            reminder_name = x.get("name")
            break
    for x in context.user_data["reminder_timings"]:
        if x.get("id") == reminder_id:
            remind_hour = x.get("hour(s)")
            remind_minute = x.get("minute(s)")
            remind_second = x.get("second(s)")
            break
    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            f"*⏰ Reminder Name: {reminder_name}*\n\n"
            f"Time Passed: {remind_hour} hour(s), {remind_minute} minute(s) and {remind_second} second(s)."
        ),
        parse_mode="Markdown"
    )
    for x in context.user_data["reminder_total_time"]:
        if x.get("id") == reminder_id:
            context.user_data["reminder_total_time"].remove(x)
            break
    for x in context.user_data["active_reminders"] :
        if x.get("id") == reminder_id:
            context.user_data["active_reminders"].remove(x)
            break
    for x in context.user_data["reminder_timings"]:
        if x.get("id") == reminder_id:
            context.user_data["reminder_timings"].remove(x)
            break

async def finish_habit(context:ContextTypes.DEFAULT_TYPE):
    global habit_name, habit_total_time, habit_hour, habit_minute, habit_second
    chat_id = context.job.chat_id
    habit_id = context.job.name
    habit_total_time = context.job.data
    for x in context.user_data["active_habits"] :
        if x.get("id") == habit_id:
            habit_name = x.get("name")
            break
    for x in context.user_data["habit_timings"]:
        if x.get("id") == habit_id:
            habit_hour = x.get("hour(s)")
            habit_minute = x.get("minute(s)")
            habit_second = x.get("second(s)")
            break
    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            f"*⏰ {habit_hour} hour(s), {habit_minute} minute(s) and {habit_second} second(s) has passed, it is time to {habit_name}!*"
        ),
        parse_mode="Markdown"
    )
    
async def manage_reminders_and_habits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    secondary_reply = [
    [InlineKeyboardButton("Rain Reminders", callback_data="view_weather_reminders", style="danger"), InlineKeyboardButton("Regular Reminders", callback_data="view_reminders", style="primary")],
    [InlineKeyboardButton("Habits", callback_data="view_habits", style="danger"), InlineKeyboardButton("Return", callback_data="return_to_start", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(secondary_reply)

    await update.callback_query.edit_message_text("Select a button to continue", reply_markup=reply_markup)

async def view_reminders(update:Update, context: ContextTypes.DEFAULT_TYPE):
    global manage_count
    query = update.callback_query
    if "active_reminders" not in context.user_data:
        await query.edit_message_text(text="Please set a regular reminder first to begin!")
    elif not context.user_data["active_reminders"]:
        await query.edit_message_text(text="Please set a regular reminder first to begin!")
    else:
        message = "⏰ *Active Regular Reminders:*\n\n"
        time_now = dt.datetime.now(SGT)
        for x in context.user_data["active_reminders"]:
            hour = minute = second = 0
            regular_id = x.get("id")
            regular_name = x.get("name")
            time_start = x.get("time_start")
            time_end = x.get("time_end")
            duration_left = time_end-time_now
            total_time = int(duration_left.total_seconds())
            x1 = total_time//3600
            x2 = total_time%3600
            y = x2//60
            z = x2%60
            hour += x1 
            minute += y
            second += z

            message += (
                f"Id: `{regular_id}`\n"
                f"Name: {regular_name}\n"
                f"Start Time: {time_start}\n"
                f"End Time: {time_end}\n"
                f"Duration left: {hour} Hour(s), {minute} Minute(s), {second} Second(s)\n\n"
            )
        message2 = "Copy and send the Id of the reminder you want to manage."
        manage_count = 1
        await query.edit_message_text(text=message+message2, parse_mode = "Markdown")

async def handle_manage_reminders(update:Update, context: ContextTypes.DEFAULT_TYPE):
    global regular_reminder_id, weather_reminder_id, habit_reminder_id
    if manage_count == 1:
        user_input = update.message.text.strip()
        for x in context.user_data["active_reminders"]:
            if user_input == x.get("id"):
               regular_reminder_id = x.get("id")
               await manage_regular_reminders(update, context)
    
    elif manage_count == 2:
        user_input = update.message.text.strip()
        for x in context.user_data["active_weather_reminders"]:
            if user_input == x.get("id"):
               weather_reminder_id = x.get("id")
               await manage_weather_reminders(update, context)
    
    if manage_count == 3:
        user_input = update.message.text.strip()
        for x in context.user_data["active_habits"]:
            if user_input == x.get("id"):
               habit_reminder_id = x.get("id")
               await manage_habits(update, context)

async def manage_regular_reminders(update:Update, context: ContextTypes.DEFAULT_TYPE): 
    tietiary_reply = [
    [InlineKeyboardButton("Edit Name", callback_data="edit_regular_name", style="danger"), InlineKeyboardButton("Edit Duration", callback_data="edit_regular_duration", style="primary")],
    [InlineKeyboardButton("Delete Reminder", callback_data="delete_regular_reminder", style="danger"), InlineKeyboardButton("Return", callback_data="manage_reminders_and_habits", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(tietiary_reply)
    sent_msg = await context.bot.send_message(
        chat_id=update.effective_chat.id, 
        text="Select a button to continue", 
        reply_markup=reply_markup
    )

    context.user_data["msg_id"] = sent_msg.message_id
    
async def edit_regular_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global regular_reminder_id, regular_reminder_count
    if update.callback_query:
        msg_id = context.user_data.get("msg_id")
        regular_reminder_count = 1
        if msg_id:
            await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
            del context.user_data["msg_id"]
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please state the new name of the reminder you want to change to.\n\nEnter 'cancel' to cancel.")
        return
    user_input = update.message.text.strip()
    if user_input.lower() == 'cancel':
        regular_reminder_id = regular_reminder_count = 0
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
    else:
        for x in context.user_data["active_reminders"]:
            if regular_reminder_id == x.get("id"):
                reminder_name = x.get("name")
                x["name"] = user_input
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Reminder name changed from {reminder_name} to {user_input}")
                regular_reminder_id = regular_reminder_count = 0
                break

async def edit_regular_duration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global regular_reminder_id, regular_reminder_count
    user_id = update.effective_user.id
    if update.callback_query:
        msg_id = context.user_data.get("msg_id")
        regular_reminder_count = 2
        if msg_id:
            await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
            await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many hour(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
            context.user_data["regular_time_count"] = 1
            del context.user_data["msg_id"]
        return
    else:
        time_count = context.user_data.get("regular_time_count")
        if time_count == 1:
            user_input = update.message.text.strip()
            if user_input.isdigit():
                regular_hours = int(user_input)
                if regular_hours >= 0:
                    regular_hour = regular_hours
                    regular_total_time = regular_hour * 3600
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many minute(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                    context.user_data["regular_time_count"] = 2
                    context.user_data["regular_hour"] = regular_hour
                    context.user_data["regular_total_time"] = regular_total_time
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")       
            elif user_input.lower() == 'cancel':
                regular_reminder_id = regular_reminder_count = regular_hour = regular_minute = regular_second = regular_total_time = 0
                context.user_data["regular_time_count"] = 0
                context.user_data["regular_hour"] = 0
                context.user_data["regular_total_time"] = 0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
            
        elif time_count == 2:
            user_input = update.message.text.strip()
            regular_hour = context.user_data.get("regular_hour")
            regular_total_time = context.user_data.get("regular_total_time")
            if user_input.isdigit():
                regular_minutes = int(user_input)
                if regular_minutes >= 0:
                    if regular_minutes >= 60:
                        x = regular_minutes/60
                        regular_hour += int(x)
                        regular_minute = regular_minutes%60
                        regular_total_time += regular_minute * 60 + int(x) *3600
                        await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many second(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                        context.user_data["regular_time_count"] = 3
                        context.user_data["regular_hour"] = regular_hour
                        context.user_data["regular_total_time"] = regular_total_time
                        context.user_data["regular_minute"] = regular_minute
                    else:
                        regular_minute = regular_minutes
                        regular_total_time += regular_minute * 60
                        await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many second(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                        context.user_data["regular_time_count"] = 3
                        context.user_data["regular_hour"] = regular_hour
                        context.user_data["regular_total_time"] = regular_total_time
                        context.user_data["regular_minute"] = regular_minute
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
            elif user_input.lower() == 'cancel':
                regular_reminder_id = regular_reminder_count = time_count = regular_hour = regular_minute = regular_second = regular_total_time = time_count = 0
                context.user_data["regular_time_count"] = 0
                context.user_data["regular_hour"] = 0
                context.user_data["regular_total_time"] = 0
                context.user_data["regular_minute"] = 0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
            
        elif time_count == 3:
            regular_hour = context.user_data.get("regular_hour")
            regular_total_time = context.user_data.get("regular_total_time")
            regular_minute = context.user_data.get("regular_minute")
            user_input = update.message.text.strip()
            if user_input.isdigit(): 
                regular_seconds = int(user_input)
                if regular_seconds >= 0:
                    if regular_seconds >= 60:
                        y = regular_seconds/60
                        regular_minute += int(y)
                        if regular_minute >= 60:
                            a = regular_minute/60
                            regular_hour += int(a)
                            regular_minute = regular_minute%60
                        regular_second = regular_seconds%60
                        regular_total_time += regular_second + int(y) * 60
                        time_now = dt.datetime.now(SGT)
                        time_till_end = dt.timedelta(seconds=regular_total_time)
                        time_end = time_now + time_till_end
                        for x in context.user_data["active_reminders"]:
                            if x.get("id") == regular_reminder_id:
                                temp_start = x.get("time_start")
                                time_passed = int((time_now - temp_start).total_seconds())
                                x["time_end"] = time_end
                                current_job = context.job_queue.get_jobs_by_name(regular_reminder_id)
                                for job in current_job:
                                    job.schedule_removal()
                                    break
                                x["duration"] = regular_total_time + time_passed
                                if regular_total_time > 0:
                                    context.job_queue.run_once(
                                        finish_reminder,
                                        when=regular_total_time,
                                        name = regular_reminder_id,
                                        chat_id=update.effective_chat.id,
                                        user_id= user_id,
                                        data=(regular_reminder_id)
                                    )
                                break
                        for x in context.user_data["reminder_total_time"]:
                            if x.get("id") == regular_reminder_id:
                                x["duration"] = regular_total_time + time_passed
                                break
                        for x in context.user_data["reminder_timings"]:
                            if x.get("id") == regular_reminder_id:
                                hour = x.get("hour(s)")
                                minute = x.get("minute(s)")
                                second = x.get("second(s)")
                                x["hour(s)"] = regular_hour
                                x["minute(s)"] = regular_minute
                                x["second(s)"] = regular_second
                                break
                        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Reminder duration changed from {hour} hour(s), {minute} minute(s), {second} second(s) to {regular_hour} hour(s), {regular_minute} minute(s), {regular_second} second(s)")
                        regular_reminder_count = 0
                        context.user_data["regular_time_count"] = 0
                        context.user_data["regular_hour"] = 0
                        context.user_data["regular_total_time"] = 0
                        context.user_data["regular_minute"] = 0
                    else:
                        regular_second = regular_seconds
                        regular_total_time += regular_second
                        time_now = dt.datetime.now(SGT)
                        time_till_end = dt.timedelta(seconds=regular_total_time)
                        time_end = time_now + time_till_end
                        for x in context.user_data["active_reminders"]:
                            if x.get("id") == regular_reminder_id:
                                temp_start = x.get("time_start")
                                time_passed = int((time_now - temp_start).total_seconds())
                                x["time_end"] = time_end
                                current_job = context.job_queue.get_jobs_by_name(regular_reminder_id)
                                for job in current_job:
                                    job.schedule_removal()
                                    break
                                x["duration"] = regular_total_time + time_passed
                                if regular_total_time > 0:
                                    context.job_queue.run_once(
                                        finish_reminder,
                                        when=regular_total_time,
                                        name = regular_reminder_id,
                                        chat_id=update.effective_chat.id,
                                        user_id= user_id,
                                        data=(regular_reminder_id)
                                    )
                                break
                        for x in context.user_data["reminder_total_time"]:
                            if x.get("id") == regular_reminder_id:
                                x["duration"] = regular_total_time + time_passed
                                break
                        for x in context.user_data["reminder_timings"]:
                            if x.get("id") == regular_reminder_id:
                                hour = x.get("hour(s)")
                                minute = x.get("minute(s)")
                                second = x.get("second(s)")
                                x["hour(s)"] = regular_hour
                                x["minute(s)"] = regular_minute
                                x["second(s)"] = regular_second
                                break
                        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Reminder duration changed from {hour} hour(s), {minute} minute(s), {second} second(s) to {regular_hour} hour(s), {regular_minute} minute(s), {regular_second} second(s)")
                        context.user_data["regular_time_count"] = 0
                        context.user_data["regular_hour"] = 0
                        context.user_data["regular_total_time"] = 0
                        context.user_data["regular_minute"] = 0
                        regular_reminder_count = 0
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
            elif user_input.lower() == 'cancel':
                regular_reminder_id = regular_reminder_count = regular_hour = regular_minute = regular_second = regular_total_time = 0
                context.user_data["regular_time_count"] = 0
                context.user_data["regular_hour"] = 0
                context.user_data["regular_total_time"] = 0
                context.user_data["regular_minute"] = 0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
            
async def delete_regular_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global regular_reminder_id, regular_reminder_count
    for x in context.user_data["active_reminders"]:
        if x.get("id") == regular_reminder_id:
            name = x.get("name")
            break
    if update.callback_query:
        msg_id = context.user_data.get("msg_id")
        regular_reminder_count = 3
        if msg_id:
            await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
            del context.user_data["msg_id"]
            await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Enter 'confirm' to confirm the deletion of {name}.\n\nEnter 'cancel' to cancel.")
        return
    else:
        user_input = update.message.text
        if user_input.lower() == 'confirm':
            current_job = context.job_queue.get_jobs_by_name(regular_reminder_id)
            for job in current_job:
                job.schedule_removal()
                break
            for x in context.user_data["active_reminders"]:
                if x.get("id") == regular_reminder_id:
                    context.user_data["active_reminders"].remove(x)
                    break
            for x in context.user_data["reminder_timings"]:
                if x.get("id") == regular_reminder_id:
                    context.user_data["reminder_timings"].remove(x)
                    break
            for x in context.user_data["reminder_total_time"]:
                if x.get("id") == regular_reminder_id:
                    context.user_data["reminder_total_time"].remove(x)
                    break
            regular_reminder_id = regular_reminder_count = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text=f"{name} has been deleted.")
        elif user_input.lower() =='cancel':
            regular_reminder_id = regular_reminder_count = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
                          
async def manage_weather_reminders(update:Update, context: ContextTypes.DEFAULT_TYPE): 
    tietiary_reply = [
    [InlineKeyboardButton("Edit Location", callback_data="edit_location", style="danger"), InlineKeyboardButton("Edit Duration", callback_data="edit_weather_duration", style="primary")],
    [InlineKeyboardButton("Delete Reminder", callback_data="delete_weather_reminder", style="danger"), InlineKeyboardButton("Return", callback_data="manage_reminders_and_habits", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(tietiary_reply)
    sent_msg = await context.bot.send_message(
        chat_id=update.effective_chat.id, 
        text="Select a button to continue", 
        reply_markup=reply_markup
    )

    context.user_data["weather_msg_id"] = sent_msg.message_id
    
async def edit_weather_duration(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global weather_reminder_id, weather_reminder_count
    user_id = update.effective_user.id
    if update.callback_query:
        msg_id = context.user_data.get("weather_msg_id")
        weather_reminder_count = 2
        if msg_id:
            await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
            await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many hour(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
            context.user_data["weather_time_count"] = 1
            del context.user_data["weather_msg_id"]
        return
    else:
        time_count = context.user_data.get("weather_time_count")
        if time_count == 1:
            user_input = update.message.text.strip()
            if user_input.isdigit():
                weather_edit_hours = int(user_input)
                if weather_edit_hours >= 0:
                    weather_edit_hour = weather_edit_hours
                    weather_edit_total_time = weather_edit_hour * 3600
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many minute(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                    context.user_data["weather_time_count"] = 2                    
                    context.user_data["weather_edit_hour"] = weather_edit_hour
                    context.user_data["weather_edit_total_time"] = weather_edit_total_time
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")       
            elif user_input.lower() == 'cancel':
                weather_reminder_id = weather_reminder_count = 0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
            
        elif time_count == 2:
            user_input = update.message.text.strip()
            weather_edit_hour = context.user_data.get("weather_edit_hour")
            weather_edit_total_time = context.user_data.get("weather_edit_total_time")
            if user_input.isdigit():
                weather_edit_minutes = int(user_input)
                if weather_edit_minutes >= 0:
                    if weather_edit_minutes >= 60:
                        x = weather_edit_minutes/60
                        weather_edit_hour += int(x)
                        weather_edit_minute = weather_edit_minutes%60
                        weather_edit_total_time += weather_edit_minute * 60 + int(x) *3600
                        await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many second(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                        context.user_data["weather_time_count"] = 3
                        context.user_data["weather_edit_minute"] = weather_edit_minutes
                        context.user_data["weather_edit_hour"] = weather_edit_hour
                        context.user_data["weather_edit_total_time"] = weather_edit_total_time
                    else:
                        weather_edit_minute = weather_edit_minutes
                        weather_edit_total_time += weather_edit_minute * 60
                        await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many second(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                        context.user_data["weather_time_count"] = 3
                        context.user_data["weather_edit_hour"] = weather_edit_hour
                        context.user_data["weather_edit_total_time"] = weather_edit_total_time
                        context.user_data["weather_edit_minute"] = weather_edit_minute
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
            elif user_input.lower() == 'cancel':
                weather_reminder_id = weather_reminder_count =0
                context.user_data["weather_time_count"] = 0
                context.user_data["weather_edit_hour"] = 0
                context.user_data["weather_edit_total_time"] = 0
                context.user_data["weather_edit_minute"] = 0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
            
        elif time_count == 3:
            user_input = update.message.text.strip()
            weather_edit_hour = context.user_data.get("weather_edit_hour")
            weather_edit_total_time = context.user_data.get("weather_edit_total_time")
            weather_edit_minute = context.user_data.get("weather_edit_minute")
            if user_input.isdigit():
                weather_edit_seconds = int(user_input)
                if weather_edit_seconds >= 0:
                    if weather_edit_seconds >= 60:
                        y = weather_edit_seconds/60
                        weather_edit_minute += int(y)
                        if weather_edit_minute >= 60:
                            a = weather_edit_minute/60
                            weather_edit_hour += int(a)
                            weather_edit_minute = weather_edit_minute%60
                        weather_edit_second = weather_edit_seconds%60
                        weather_edit_total_time += weather_edit_second + int(y) * 60
                        time_now = dt.datetime.now(SGT)
                        time_till_end = dt.timedelta(seconds=weather_edit_total_time)
                        time_end = time_now + time_till_end
                        for x in context.user_data["active_weather_reminders"]:
                            if x.get("id") == weather_reminder_id:
                                temp_id = x.get("id")
                                temp_start = x.get("time_start")
                                time_passed = int((time_now - temp_start).total_seconds())
                                x["time_end"] = time_end
                                current_job = context.job_queue.get_jobs_by_name(temp_id)
                                for job in current_job:
                                    job.schedule_removal()
                                    break
                                x["duration"] = weather_edit_total_time + time_passed 
                                temp_lat = x.get("latitude")
                                temp_long = x.get("longitude") 
                                if weather_edit_total_time > 0:
                                    context.job_queue.run_once(
                                        rain_reminder_callback,
                                        when=weather_edit_total_time,
                                        name = weather_reminder_id,
                                        chat_id=update.effective_chat.id,
                                        user_id= user_id,
                                        data=(temp_lat, temp_long, weather_reminder_id)
                                    )
                                break
                        for x in context.user_data["weather_timings"]:
                            if x.get("id") == weather_reminder_id:
                                hour = x.get("hour(s)")
                                minute = x.get("minute(s)")
                                second = x.get("second(s)")
                                x["weather_total_time"] = weather_edit_total_time + time_passed
                                x["hour(s)"] = weather_edit_hour
                                x["minute(s)"] = weather_edit_minute
                                x["second(s)"] = weather_edit_second
                                break
                        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Reminder duration changed from {hour} hour(s), {minute} minute(s), {second} second(s) to {weather_edit_hour} hour(s), {weather_edit_minute} minute(s), {weather_edit_second} second(s)")
                        weather_reminder_id = time_count = weather_reminder_count = 0
                        context.user_data["weather_time_count"] = 0
                        context.user_data["weather_edit_hour"] = 0
                        context.user_data["weather_edit_total_time"] = 0
                        context.user_data["weather_edit_minute"] = 0
                    else:
                        weather_edit_second = weather_edit_seconds
                        weather_edit_total_time += weather_edit_second
                        time_now = dt.datetime.now(SGT)
                        time_till_end = dt.timedelta(seconds=weather_edit_total_time)
                        time_end = time_now + time_till_end
                        for x in context.user_data["active_weather_reminders"]:
                            if x.get("id") == weather_reminder_id:
                                temp_id = x.get("id")
                                temp_start = x.get("time_start")
                                time_passed = int((time_now - temp_start).total_seconds())
                                x["time_end"] = time_end
                                current_job = context.job_queue.get_jobs_by_name(temp_id)
                                for job in current_job:
                                    job.schedule_removal()
                                    break
                                x["duration"] = weather_edit_total_time + time_passed
                                temp_lat = x.get("latitude")
                                temp_long = x.get("longitude") 
                                if weather_edit_total_time > 0:
                                    context.job_queue.run_once(
                                        rain_reminder_callback,
                                        when=weather_edit_total_time,
                                        name = weather_reminder_id,
                                        chat_id=update.effective_chat.id,
                                        user_id= user_id,
                                        data=(temp_lat, temp_long, weather_reminder_id)
                                    )
                                break
                        for x in context.user_data["weather_timings"]:
                            if x.get("id") == weather_reminder_id:
                                hour = x.get("hour(s)")
                                minute = x.get("minute(s)")
                                second = x.get("second(s)")
                                x["weather_total_time"] = weather_edit_total_time + time_passed
                                x["hour(s)"] = weather_edit_hour
                                x["minute(s)"] = weather_edit_minute
                                x["second(s)"] = weather_edit_second
                                break
                        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Reminder duration changed from {hour} hour(s), {minute} minute(s), {second} second(s) to {weather_edit_hour} hour(s), {weather_edit_minute} minute(s), {weather_edit_second} second(s)")
                        time_count = weather_reminder_count = 0
                        context.user_data["weather_time_count"] = 0
                        context.user_data["weather_edit_hour"] = 0
                        context.user_data["weather_edit_total_time"] = 0
                        context.user_data["weather_edit_minute"] = 0
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
            elif user_input.lower() == 'cancel':
                weather_reminder_id = weather_reminder_count = weather_edit_hour = weather_edit_minute = weather_edit_second = weather_edit_total_time = time_count = 0
                context.user_data["weather_time_count"] = 0
                context.user_data["weather_edit_hour"] = 0
                context.user_data["weather_edit_total_time"] = 0
                context.user_data["weather_edit_minute"] = 0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
        
async def delete_weather_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global weather_reminder_id, weather_reminder_count
    for x in context.user_data["active_weather_reminders"]:
        if x.get("id") == weather_reminder_id:
            name = x.get("town_name")
            break
    if update.callback_query:
        msg_id = context.user_data.get("weather_msg_id")
        weather_reminder_count = 3
        if msg_id:
            await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
            await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Enter 'confirm' to confirm the deletion of rain reminder for {name}.\n\nEnter 'cancel' to cancel.")
            del context.user_data["weather_msg_id"]
        return
    else:
        user_input = update.message.text
        if user_input.lower() == 'confirm':
            current_job = context.job_queue.get_jobs_by_name(weather_reminder_id)
            for job in current_job:
                job.schedule_removal()
                break
            for x in context.user_data["active_weather_reminders"]:
                if x.get("id") == weather_reminder_id:
                    context.user_data["active_weather_reminders"].remove(x)
                    break
            for x in context.user_data["weather_timings"]:
                if x.get("id") == weather_reminder_id:
                    context.user_data["weather_timings"].remove(x)
                    break
            weather_reminder_id = weather_reminder_count = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Rain reminder for {name} has been deleted.")
        elif user_input.lower() =='cancel':
            weather_reminder_id = weather_reminder_count = 0
            await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")

async def edit_location(update:Update, context: ContextTypes.DEFAULT_TYPE): 
    global location_count, weather_reminder_count, location_hand, location_text
    msg_id = context.user_data.get("weather_msg_id")
    user_id = update.effective_user.id
    if update.callback_query:
        location_hand = 2
        location_text = 1
        await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
        await context.bot.send_video(
            chat_id=update.callback_query.message.chat_id, 
            video = "BAACAgUAAxkBAAIKlWseWKj6PI67kr-Mc-1z_cusm-JIAAJEJQACrz7xVOeigTUQDBV9PQQ",
            caption="📍 Please share your new location to get started.\n Tutorial can be found below.\n Input 'cancel' to cancel this process.",
            )
        del context.user_data["weather_msg_id"]
        return
    elif update.message.location:
        user_location = update.message.location
        latitude = user_location.latitude
        longitude = user_location.longitude
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Received your new coordinates: Latitude: {latitude}, Longitude: {longitude}.")
        time_now = dt.datetime.now(SGT)
        for x in context.user_data["active_weather_reminders"]:
            if x.get("id") == weather_reminder_id:
                temp_id = x.get("id")
                temp_start = x.get("time_start")
                time_passed = int((time_now - temp_start).total_seconds())
                duration = x.get("duration")
                weathersss_total_time = duration - time_passed
                x["latitude"] = latitude
                x["longitude"] = longitude                
                current_job = context.job_queue.get_jobs_by_name(temp_id)
                for job in current_job:
                    job.schedule_removal()
                    break
                if weathersss_total_time > 0:
                    context.job_queue.run_once(
                        rain_reminder_callback,
                        when=weathersss_total_time,
                        name = weather_reminder_id,
                        chat_id=update.effective_chat.id,
                        user_id= user_id,
                        data=(latitude, longitude, weather_reminder_id)
                    )
                break
        for x in context.user_data["weather_timings"]:
            if x.get("id") == weather_reminder_id:
                x["latitude"] = latitude
                x["longitude"] = longitude
                break
        location_count = location_hand = location_text = weather_reminder_count = weather_reminder_id = 0

async def view_habits(update:Update, context: ContextTypes.DEFAULT_TYPE):
    global manage_count
    query = update.callback_query
    if "active_habits" not in context.user_data:
        await query.edit_message_text(text="Please set a habit first to begin!")
    elif not context.user_data["active_habits"]:
        await query.edit_message_text(text="Please set a habit first to begin!")
    else:
        message = "✅ *Active Habits:*\n\n"
        for x in context.user_data["active_habits"]:
            hour = minute = second = 0
            habit_id = x.get("id")
            habit_name = x.get("name")
            time_start = x.get("time_start")
            intervals = x.get("interval(s)")
            total_time = int(intervals)
            x1 = total_time//3600
            x2 = total_time%3600
            y = x2//60
            z = x2%60
            hour += x1 
            minute += y
            second += z

            message += (
                f"Id: `{habit_id}`\n"
                f"Name: {habit_name}\n"
                f"Start Time: {time_start}\n"
                f"Interval: Every {hour} Hour(s), {minute} Minute(s), {second} Second(s)\n\n"
            )
        message2 = "Copy and send the Id of the habit you want to manage."
        manage_count = 3
        await query.edit_message_text(text=message+message2, parse_mode = "Markdown")
        
async def manage_habits(update:Update, context: ContextTypes.DEFAULT_TYPE): 
    tietiary_reply = [
    [InlineKeyboardButton("Edit Name", callback_data="edit_habit_name", style="danger"), InlineKeyboardButton("Edit Intervals", callback_data="edit_intervals", style="primary")],
    [InlineKeyboardButton("Delete Habit", callback_data="delete_habits", style="danger"), InlineKeyboardButton("Return", callback_data="manage_reminders_and_habits", style="primary")],
    ]
    reply_markup = InlineKeyboardMarkup(tietiary_reply)
    sent_msg = await context.bot.send_message(
        chat_id=update.effective_chat.id, 
        text="Select a button to continue", 
        reply_markup=reply_markup
    )

    context.user_data["habit_msg_id"] = sent_msg.message_id
    
async def edit_habit_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global habit_reminder_id, edit_habit_count
    if update.callback_query:
        msg_id = context.user_data.get("habit_msg_id")
        edit_habit_count = 1
        if msg_id:
            await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
            await context.bot.send_message(chat_id=update.effective_chat.id, text="Please state the new name of the habit you want to change to.\n\nEnter 'cancel' to cancel.")
            del context.user_data["habit_msg_id"]
        return
    user_input = update.message.text.strip()
    if user_input.lower() == 'cancel':
        habit_reminder_id = edit_habit_count = 0
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
    else:
        for x in context.user_data["active_habits"]:
            if habit_reminder_id == x.get("id"):
                habit_edit_name = x.get("name")
                x["name"] = user_input
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Habit name changed from {habit_edit_name} to {user_input}")
                habit_reminder_id = edit_habit_count = 0
                break

async def delete_habits (update: Update, context: ContextTypes.DEFAULT_TYPE):
    global habit_reminder_id, edit_habit_count
    for x in context.user_data["active_habits"]:
        if x.get("id") == habit_reminder_id:
            name = x.get("name")
            break
    if update.callback_query:
        msg_id = context.user_data.get("habit_msg_id")
        edit_habit_count = 3
        if msg_id:
            await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
            await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Enter 'confirm' to confirm the deletion of {name}.\n\nEnter 'cancel' to cancel.")
            del context.user_data["habit_msg_id"]
        return
    else:
        user_input = update.message.text.strip()
        if user_input.lower() == 'confirm':
            current_job = context.job_queue.get_jobs_by_name(habit_reminder_id)
            for job in current_job:
                job.schedule_removal()
                break
            for x in context.user_data["active_habits"]:
                if x.get("id") == habit_reminder_id:
                    context.user_data["active_habits"].remove(x)
                    habit_reminder_id = edit_habit_count = 0
                    break
            for x in context.user_data["habit_timings"]:
                if x.get("id") == habit_reminder_id:
                    context.user_data["habit_timings"].remove(x)
                    habit_reminder_id = edit_habit_count = 0
                    break
            await context.bot.send_message(chat_id=update.effective_chat.id, text=f"{name} has been deleted.")
        elif user_input.lower() =='cancel':
            habit_reminder_id = edit_habit_count = 0
        
async def edit_intervals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global habit_reminder_id, edit_habit_count
    user_id = update.effective_user.id
    if update.callback_query:
        msg_id = context.user_data.get("habit_msg_id")
        if msg_id:
            edit_habit_count = 2
            await context.bot.delete_message(chat_id = update.effective_chat.id, message_id = msg_id)
            await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many hour(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
            context.user_data["habit_time_count"] = 1
            del context.user_data["habit_msg_id"]
        return
    else:
        time_count = context.user_data.get("habit_time_count")
        if time_count == 1:
            user_input = update.message.text.strip()
            if user_input.isdigit():
                habit_edit_hours = int(user_input)
                if habit_edit_hours >= 0:
                    habit_edit_hour = habit_edit_hours
                    habit_edit_total_time = habit_edit_hour * 3600
                    context.user_data["habit_time_count"] = 2                    
                    context.user_data["habit_edit_hour"] = habit_edit_hour
                    context.user_data["habit_edit_total_time"] = habit_edit_total_time
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many minute(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")       
            elif user_input.lower() == 'cancel':
                habit_reminder_id = edit_habit_count = 0
                context.user_data["habit_time_count"] = 0
                context.user_data["habit_edit_hour"] = 0
                context.user_data["habit_edit_total_time"] = 0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
            
        elif time_count == 2:
            user_input = update.message.text.strip()
            habit_edit_hour = context.user_data.get("habit_edit_hour")
            habit_edit_total_time = context.user_data.get("habit_edit_total_time")
            if user_input.isdigit():
                habit_edit_minutes = int(user_input)
                if habit_edit_minutes >= 0:
                    if habit_edit_minutes >= 60:
                        x = habit_edit_minutes/60
                        habit_edit_hour += int(x)
                        habit_edit_minute = habit_edit_minutes%60
                        habit_edit_total_time += habit_edit_minute * 60 + int(x) *3600
                        await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many second(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                        context.user_data["habit_time_count"] = 3                   
                        context.user_data["habit_edit_hour"] = habit_edit_hour
                        context.user_data["habit_edit_total_time"] = habit_edit_total_time
                        context.user_data["habit_edit_minute"] = habit_edit_minute
                    else:
                        habit_edit_minute = habit_edit_minutes
                        habit_edit_total_time += habit_edit_minute * 60
                        await context.bot.send_message(chat_id=update.effective_chat.id, text="State how many second(s) from now do you want to be notified at.\n\nEnter 'cancel' to cancel.")
                        context.user_data["habit_time_count"] = 3
                        context.user_data["habit_edit_hour"] = habit_edit_hour
                        context.user_data["habit_edit_total_time"] = habit_edit_total_time
                        context.user_data["habit_edit_minute"] = habit_edit_minute
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
            elif user_input.lower() == 'cancel':
                habit_reminder_id = edit_habit_count =0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")
                context.user_data["habit_time_count"] = 0
                context.user_data["habit_edit_hour"] = 0
                context.user_data["habit_edit_total_time"] = 0
                context.user_data["habit_edit_minute"] = 0
        elif time_count == 3:
            user_input = update.message.text.strip()                   
            habit_edit_hour = context.user_data["habit_edit_hour"]
            habit_edit_total_time = context.user_data["habit_edit_total_time"]
            habit_edit_minute = context.user_data["habit_edit_minute"]
            if user_input.isdigit():
                habit_edit_seconds = int(user_input)
                if habit_edit_seconds >= 0:
                    if habit_edit_seconds >= 60:
                        y = habit_edit_seconds/60
                        habit_edit_minute += int(y)
                        if habit_edit_minute >= 60:
                            a = habit_edit_minute/60
                            habit_edit_hour += int(a)
                            habit_edit_minute = habit_edit_minute%60
                        habit_edit_second = habit_edit_seconds%60
                        habit_edit_total_time += habit_edit_second + int(y) * 60
                        for x in context.user_data["active_habits"]:
                            if x.get("id") == habit_reminder_id:
                                temp_id = x.get("id")
                                current_job = context.job_queue.get_jobs_by_name(temp_id)
                                for job in current_job:
                                    job.schedule_removal()
                                    break
                                x["interval(s)"] = habit_edit_total_time
                                if habit_edit_total_time > 0:
                                    context.job_queue.run_custom(
                                        finish_habit,
                                        job_kwargs={
                                            "trigger": "interval",
                                            "seconds": habit_edit_total_time,
                                        },
                                        name = habit_reminder_id,
                                        chat_id=update.effective_chat.id,
                                        user_id=user_id,
                                        data=habit_edit_total_time
                                    )
                                break
                        for x in context.user_data["habit_timings"]:
                            if x.get("id") == habit_reminder_id:
                                hour = x.get("hour(s)")
                                minute = x.get("minute(s)")
                                second = x.get("second(s)")
                                x["interval(s)"] = habit_edit_total_time
                                x["hour(s)"] = habit_edit_hour
                                x["minute(s)"] = habit_edit_minute
                                x["second(s)"] = habit_edit_second
                                break
                        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Habit intervals changed from Every {hour} hour(s), {minute} minute(s), {second} second(s) to Every {habit_edit_hour} hour(s), {habit_edit_minute} minute(s), {habit_edit_second} second(s)")
                        habit_reminder_id = time_count = edit_habit_count = 0
                        context.user_data["habit_time_count"] = 0
                        context.user_data["habit_edit_hour"] = 0
                        context.user_data["habit_edit_total_time"] = 0
                        context.user_data["habit_edit_minute"] = 0
                    else:
                        habit_edit_second = habit_edit_seconds
                        habit_edit_total_time += habit_edit_second
                        for x in context.user_data["active_habits"]:
                            if x.get("id") == habit_reminder_id:
                                temp_id = x.get("id")
                                current_job = context.job_queue.get_jobs_by_name(temp_id)
                                for job in current_job:
                                    job.schedule_removal()
                                    break
                                x["interval(s)"] = habit_edit_total_time
                                if habit_total_time > 0:
                                    context.job_queue.run_custom(
                                        finish_habit,
                                        job_kwargs={
                                            "trigger": "interval",
                                            "seconds": habit_edit_total_time,
                                        },
                                        name = habit_reminder_id,
                                        chat_id=update.effective_chat.id,
                                        user_id=user_id,
                                        data=habit_edit_total_time
                                    )
                                break
                        for x in context.user_data["habit_timings"]:
                            if x.get("id") == habit_reminder_id:
                                hour = x.get("hour(s)")
                                minute = x.get("minute(s)")
                                second = x.get("second(s)")
                                x["interval(s)"] = habit_edit_total_time
                                x["hour(s)"] = habit_edit_hour
                                x["minute(s)"] = habit_edit_minute
                                x["second(s)"] = habit_edit_second
                                break
                        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Habit intervals changed from Every {hour} hour(s), {minute} minute(s), {second} second(s) to Every {habit_edit_hour} hour(s), {habit_edit_minute} minute(s), {habit_edit_second} second(s)")
                        habit_reminder_id = time_count = edit_habit_count = 0
                        context.user_data["habit_time_count"] = 0
                        context.user_data["habit_edit_hour"] = 0
                        context.user_data["habit_edit_total_time"] = 0
                        context.user_data["habit_edit_minute"] = 0
                else:
                    await context.bot.send_message(chat_id=update.effective_chat.id, text="Please enter a number greater or equal to 0.")
            elif user_input.lower() == 'cancel':
                habit_reminder_id = edit_habit_count = habit_edit_hour = habit_edit_minute = habit_edit_second = habit_edit_total_time = 0
                context.user_data["habit_time_count"] = 0
                context.user_data["habit_edit_hour"] = 0
                context.user_data["habit_edit_total_time"] = 0
                context.user_data["habit_edit_minute"] = 0
                await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Canceled.")

async def done(update: Update, context: ContextTypes.DEFAULT_TYPE):
     await update.callback_query.edit_message_text("Thank you for using the bot! If you need further assistance, feel free to reach out.")

if __name__ == '__main__':
    custom_request = HTTPXRequest(http_version="1.1")
    application = ApplicationBuilder().token(TOKEN).build()
    start_handler = CommandHandler('start', start) 
    application.add_handler(CallbackQueryHandler(set_location, pattern="^set_location$"))
    application.add_handler(CallbackQueryHandler(track_habits, pattern="^track_habits$"))
    application.add_handler(CallbackQueryHandler(set_reminders, pattern="^set_reminders$"))
    application.add_handler(CallbackQueryHandler(weather_assistant, pattern="^weather_assistant$"))
    application.add_handler(CallbackQueryHandler(two_hour_forecast, pattern="^two_hour_forecast$"))
    application.add_handler(CallbackQueryHandler(set_rain_reminders, pattern="^set_rain_reminders$"))
    application.add_handler(CallbackQueryHandler(live_weather_data, pattern="^live_weather_data$"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_all_text))
    application.add_handler(CallbackQueryHandler(weather_reminder_hours, pattern="^weather_reminder_hours$"))
    application.add_handler(CallbackQueryHandler(set_reminder_hours,pattern="^set_reminder_hours$"))
    application.add_handler(CallbackQueryHandler(weather_reminder_minutes, pattern="^weather_reminder_minutes$"))
    application.add_handler(CallbackQueryHandler(set_reminder_minutes, pattern="^set_reminder_minutes$"))
    application.add_handler(CallbackQueryHandler(weather_reminder_seconds, pattern="^weather_reminder_seconds$"))  
    application.add_handler(CallbackQueryHandler(set_reminder_seconds, pattern="^set_reminder_seconds$"))     
    application.add_handler(CallbackQueryHandler(handle_rain_reminder, pattern="^handle_rain_reminder$"))
    application.add_handler(CallbackQueryHandler(rain_reminder_callback, pattern="^rain_reminder_callback$"))
    application.add_handler(CallbackQueryHandler(handle_reminder, pattern="^handle_reminder$"))
    application.add_handler(CallbackQueryHandler(finish_reminder, pattern="^finish_reminder$"))
    application.add_handler(CallbackQueryHandler(done, pattern="^done$"))
    application.add_handler(CallbackQueryHandler(view_weather_reminders, pattern="^view_weather_reminders$"))
    application.add_handler(CallbackQueryHandler(manage_reminders_and_habits, pattern="^manage_reminders_and_habits$"))
    application.add_handler(CallbackQueryHandler(view_reminders, pattern="^view_reminders$"))
    application.add_handler(CallbackQueryHandler(view_habits, pattern="^view_habits$"))
    application.add_handler(CallbackQueryHandler(handle_habit, pattern="^handle_habit$"))
    application.add_handler(CallbackQueryHandler(handle_habit_time, pattern="^handle_habit_time$"))
    application.add_handler(CallbackQueryHandler(finish_habit, pattern="^finish_habit$"))
    application.add_handler(CallbackQueryHandler(edit_habit_name, pattern="^edit_habit_name$"))
    application.add_handler(CallbackQueryHandler(edit_intervals, pattern="^edit_intervals$"))
    application.add_handler(CallbackQueryHandler(delete_habits, pattern="^delete_habits$"))
    application.add_handler(CallbackQueryHandler(edit_regular_duration, pattern="^edit_regular_duration$"))
    application.add_handler(CallbackQueryHandler(edit_regular_name, pattern="^edit_regular_name$"))
    application.add_handler(CallbackQueryHandler(delete_regular_reminder, pattern="^delete_regular_reminder$"))
    application.add_handler(CallbackQueryHandler(edit_weather_duration, pattern="^edit_weather_duration$"))
    application.add_handler(CallbackQueryHandler(delete_weather_reminder, pattern="^delete_weather_reminder$"))
    application.add_handler(CallbackQueryHandler(edit_location, pattern="^edit_location$"))
    application.add_handler(CallbackQueryHandler(return_to_start, pattern="^return_to_start$"))
    the_location_handler = MessageHandler(filters.LOCATION, location_handler)
    application.add_handler(start_handler)
    application.add_handler(the_location_handler)
    application.run_polling()