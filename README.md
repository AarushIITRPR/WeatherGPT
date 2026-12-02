# WeatherGPT

An academic irrigation decision-support project combining live weather, simulated soil-moisture readings, agricultural literature research and a web interface.

## Repository contents

- [`weathergpt-app/`](weathergpt-app/) — React application, Python/FastAPI backend, tests and setup instructions.
- [`outputs/weathergpt-site/`](outputs/weathergpt-site/) — earlier interactive project presentation with animated weather and technology scenes.
- [`outputs/weathergpt-report/`](outputs/weathergpt-report/) — project report in PDF and editable Word formats.

## Run the application

Install Python and Node.js, then on Windows:

```powershell
cd weathergpt-app
./start.ps1
```

Open http://127.0.0.1:8780/. Connect your own Groq API key in Settings to enable literature research and speech transcription. See the [application README](weathergpt-app/README.md) for setup, configuration and implementation details.

The project uses live Open-Meteo forecasts and simulated soil observations. The report describes the intended literature-driven system and records remaining integration work. This is a student prototype, not a field-validated irrigation prescription.

## View the presentation website

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory outputs/weathergpt-site
```

Open http://127.0.0.1:8765/. The presentation website is separate from the operational application.

Credentials, local databases, dependencies, build outputs and temporary development files are excluded from version control. A fresh clone starts without saved farm records or API credentials.
