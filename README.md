# YOUR PROJECT TITLE
#### Video Demo:  <URL HERE>
#### Description:

Apex is a Telegram bot built to streamline daily routines and act as a Weather Assistant for people living in Singapore. 
Apex is built on python-telegram-bot (v20+) using an event-driven, asynchronous architecture (asyncio and httpx.AsyncClient) so API calls to NEA and Nominatim never block incoming messages from other interactions. Background scheduling is handled via JobQueue, pairing run_once for single-shot timers with custom interval triggers for recurring habits. Per-user state—including active schedules, timing metadata, and message IDs for clean UI message deletion—is persisted in context.user_data, ensuring each user’s schedule remains isolated and responsive.

Core Features

1. Weather Assistant & Location Weather Alerts

Apex integrates real-time environmental telemetry from Singapore’s National Environment Agency (NEA) public APIs alongside reverse geocoding via OpenStreetMap’s Nominatim service. Users can drop a Telegram location pin (guided by an embedded video tutorial) to pinpoint their nearest Singapore town or neighbourhood and inspect live station readings and weather forecast. Beyond instant lookups, users can schedule Location Weather Alerts for any future duration; when the timer expires, Apex automatically fetches updated weather conditions for those saved coordinates so users know whether to carry an umbrella before heading out.

2. Task Reminders (One-Time Timers)

For immediate, single-occurrence tasks, users can create Task Reminders with custom names and durations specified in hours, minutes, and seconds. It supports mid-flow cancellation at any prompt.

3. Habit Loops (Recurring Interval Routines)

To support consistent daily habits—such as hydration breaks, posture checks, or study intervals, Apex provides Habit Loops. Unlike one-time task reminders, Habit Loops run on custom repeating intervals powered by APScheduler triggers, continuously notifying the user at their chosen cadence until manually stopped or modified.

4. Management Dashboard
Apex allows the users to manage the various timed features. It allows one to edit the location of the Weather Alerts, edit the duration and intervals of the timed features, renaming the Task Reminders and deleting any active entries.

5. User Experience
Apex ensures that input validation automatically normalizes overflow values (such as entering 90 minutes or 120 seconds into proper hours, minutes, and seconds), rejects invalid or non-numeric entries with clear guidance, and supports mid-process cancellation across every multi-step prompt. All timestamps are localized to Singapore Standard Time (UTC+8).

Technical Architecture

Built with python-telegram-bot and httpx.AsyncClient, Apex uses non-blocking asynchronous I/O for external API requests and JobQueue for background task scheduling, persisting isolated per-user state in context.user_data. 

Future Improvements

Possible future enhancements to be added include persistent database storage (such as SQLite or PostgreSQL) so scheduled jobs survive server restarts, implementing inline keyboard pagination for large reminder lists, including a web-based dashboard to display trends, data and introducing configurable quiet hours for recurring Habit Loops so notifications never interrupt users during sleep or important work hours. It is also planned to include features like push notifications, to ensure reminders or any form of alerts is never left behind.
