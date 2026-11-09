Incase want to track europe weather
import openmeteo_requests
#openmeteo cache session(provided by openmeteo website)
cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
openmeteo = openmeteo_requests.Client(session = retry_session)
openmeteo = openmeteo_requests.AsyncClient()

async def enable_weather_assistant_europe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
		"latitude": t_latitude,
		"longitude": t_longitude,
		"hourly": ["temperature_2m", "precipitation", "wind_speed_10m"],
		"current": ["temperature_2m", "relative_humidity_2m"],
	}
    responses = await openmeteo.weather_api(url, params=params)
    response = responses[0]
    current = response.Current()
    hourly = response.Hourly()
    current_time = current.Time()
    date_time = dt.datetime.utcfromtimestamp(current_time).strftime('%Y-%m-%d %H:%M:%S')
    current_precipitation = hourly.Variables(1).Value()
    current_temperature_2m = current.Variables(0).Value()
    current_relative_humidity_2m = current.Variables(1).Value()
    await context.bot.send_message(chat_id=update.effective_chat.id, text="Weather assistant enabled. You can now receive weather updates based on your location.", show_alert=False)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Current weather data for your location: \n\nDate & Time: {date_time} \nTemperature: {current_temperature_2m}°C \nRelative Humidity: {current_relative_humidity_2m}% \nPrecipitation: {current_precipitation}mm")
