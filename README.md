# WeatherGPT

## Purpose and expected impact

WeatherGPT is a Societal Needs project built around a practical farming question: **does this field need irrigation, how much water should be applied, and when?** A weather forecast alone cannot answer it. The decision depends on existing soil moisture, crop and growth stage, soil properties, expected rainfall, and the irrigation system. Relevant agricultural guidance is also spread across research papers, extension publications and regional advisories. WeatherGPT aims to bring these inputs into one workflow so that a farmer can ask a question in ordinary language and inspect the reasoning behind the answer.

The complete solution is designed to combine live weather with field observations and crop requirements extracted from agricultural literature. The farmer supplies observations, such as soil-moisture readings, and context about the field; they should not need to research agronomic coefficients themselves. A research agent finds and reads relevant sources, identifies applicable crop and soil requirements, and retains the supporting evidence. Validated parameters then feed a numerical irrigation model that calculates water depth, whole-field volume and estimated pump time. The model explains the result in accessible language, while the application preserves the inputs, assumptions and sources for review. The prototype simulates soil-moisture sensors so this interaction can be demonstrated without installing hardware on a farm; weather comes from a live forecast service.

The intended impact is more informed irrigation planning: reducing avoidable water use and pumping effort while recognising when a crop needs water. English and Hindi questions, speech input and optional spoken answers can make the workflow easier to use, while saved analyses and visible sources help farmers, agricultural advisers and project reviewers understand how a recommendation was reached. These are expected benefits to evaluate through supervised field trials, including water applied, crop outcomes, operating effort and farmer comprehension. The goal is useful, explainable support for a field decision, with enough evidence to question or revise the recommendation.

## Repository contents

- [`weathergpt-app/`](weathergpt-app/) — React application, Python/FastAPI backend, tests and setup instructions.
- [`outputs/weathergpt-site/`](outputs/weathergpt-site/) — earlier interactive project presentation with animated weather and technology scenes.
- [`outputs/weathergpt-report/`](outputs/weathergpt-report/) — project report in PDF and editable Word formats.

## Step-by-step user guide

### 1. Get the project

Install **Git, Python and Node.js with npm**. You also need an internet connection for forecasts, literature retrieval and hosted model requests. Clone the repository and enter the application folder:

```powershell
git clone https://github.com/AarushIITRPR/WeatherGPT.git
cd WeatherGPT
cd weathergpt-app
```

Alternatively, download and extract the repository ZIP from GitHub, then open a terminal in its `weathergpt-app` folder.

### 2. Start WeatherGPT

On Windows, run:

```powershell
.\start.ps1
```

The script installs dependencies and builds the frontend when needed, then starts the backend. Keep the terminal open and visit **http://127.0.0.1:8780/** in a desktop browser.

If you prefer manual setup, run these commands from `weathergpt-app` using your Python environment:

```powershell
python -m pip install -r requirements.txt
npm install
npm run build
python run.py
```

After the initial setup, `python run.py` starts the app again. A fresh installation creates a demonstration farm profile; replace its details before analysing your own scenario.

### 3. Create and connect your Groq API key

**You need your own Groq key for AI literature research and speech-to-text.** No key is included in this repository. The live weather connection does not require you to enter a weather API key.

1. Sign in or create an account at the [Groq Console](https://console.groq.com/).
2. Open [API Keys](https://console.groq.com/keys), select **Create API Key**, and give it a recognisable name such as `WeatherGPT`.
3. Copy the key and open **Settings** in your local WeatherGPT app.
4. Paste it into **Groq API key** and click **Connect and verify**. Wait for a successful connection result; saving a key alone does not establish that the provider accepted it.

The configured research model is `openai/gpt-oss-120b`. Dictation uses `whisper-large-v3` through Groq with the **same key**. On Windows, the app encrypts the saved key for your Windows account and restores it after restarts. A restored key may show **Saved · not verified** until tested in that server session; use **Test saved key** when necessary instead of entering it again.

Keep the key in local Settings, not in source files, screenshots or GitHub issues. For environment-based configuration, copy `.env.example` to `.env`, set `MODEL_PROVIDER=groq` and supply `GROQ_API_KEY` locally. `.env` is excluded from Git. Groq's [quickstart](https://console.groq.com/docs/quickstart) explains key setup, and its [rate-limit documentation](https://console.groq.com/docs/rate-limits) explains usage allowances. A literature analysis can make several model requests, so one farmer question is not necessarily one API call.

### 4. Set up the field

Open **Field → Edit farm**. Enter the farm name, district and state, latitude and longitude, crop, growth stage, area in hectares, and irrigation method. Click **Save farm profile**.

Check the coordinates carefully: the forecast uses latitude and longitude, not just the district label. The prototype supports wheat, maize and cotton scenarios. The expandable **Soil & water parameters** section contains the calculation assumptions and pump flow; check these when preparing a demonstration. Changing the crop name does not automatically update those values.

### 5. Supply simulated soil-moisture readings

In **Field → Soil moisture**, adjust the upper and lower root-zone sliders or choose **Dry**, **Moist** or **Wet**, then click **Save readings**. Values are volumetric water content percentages (% VWC), not a generic wetness score. These controls simulate soil observations only; they do not change the weather.

Use **Reading time & CSV import** if you want to supply a timestamp or import readings using the available template. Keep observations fresh: readings older than 24 hours prevent the app from issuing an irrigation quantity until updated.

### 6. Check the live forecast

The **Live weather** panel retrieves Open-Meteo data for the saved coordinates. Review the expected rainfall, hourly chart and retrieval time. Use **Refresh** to request an update.

The application retrieves 48 hourly records and uses the next 24 hours in its irrigation calculation. If the forecast is unavailable or incomplete, analysis pauses instead of substituting invented weather. Check connectivity and retry before proceeding.

### 7. Add relevant literature if needed

Open **Sources** to inspect the reference library. You can add a public webpage or PDF URL with **Add source**, use **Index source** for references awaiting extraction, and inspect **Read passages** or the original document.

This is optional: the research agent also has document-discovery tools. Adding relevant crop or regional guidance gives you a specific source to inspect. An indexed document means its text is available; it does not by itself establish that every statement applies to the selected field.

### 8. Ask an irrigation question

Choose **Ask with these readings** from Field, or open **Ask**. Review the attached field context, select **English** or **Hindi**, and leave **Include literature research** enabled for an AI-assisted analysis.

For example:

> Should I irrigate this field? How much water should I apply, and when?

You can type, select **Dictate question** and allow microphone access, or choose **Upload audio**. Dictation places the recognised text in the question box. **Review and correct it, then click Analyse field**—speech does not submit the question automatically. Audio transcription uses Groq and requires the connected key.

### 9. Review the result and its evidence

Read the decision alongside the **gross application depth (mm)**, **water volume (litres)** and **estimated pump time (hours)**. The volume is for the selected field area, not for one plant. Expand **Water balance & assumptions** to inspect the calculation inputs and reasoning.

The **Research explanation** presents the agent's interpretation, evidence findings and follow-up questions. Inspect the cited passages and research log when reviewing a recommendation. Spoken playback is available when the browser has a suitable voice installed; text remains available otherwise.

If research is unavailable, the app labels that separately from the calculation. Check Settings or the displayed provider error. A rate limit requires waiting for the allowance to reset; re-entering the same key does not reset it. You can also turn off **Include literature research** to examine the calculator without making a research request.

### 10. Save, revisit and compare

Completed analyses appear in **Records → Analyses**. Open an entry to revisit the inputs, forecast and result used at that time, or use the result's download control to export its JSON record.

When an irrigation quantity is available, choose **Save irrigation plan**, enter a planned date/time and note, and save it. Review plans under **Records → Irrigation plans**. Marking a plan complete records its status; it does not operate a pump or alter soil-moisture readings.

For a controlled demonstration, change only the moisture readings, save them, and run another analysis. Compare the results while checking whether the live forecast also changed. To finish, stop the server with **Ctrl+C** in its terminal. Farm data and completed analyses remain in the local database for the next session.

## Prototype scope

The complete design aims to derive crop requirements from reviewed literature before calculation. In this implementation, literature research supplies evidence-linked explanations, while the calculator still uses the saved farm parameters. Automatically passing validated literature-derived parameters into the calculation remains integration work. Sensors are simulated, and results are not field-validated irrigation prescriptions. The [project report](outputs/weathergpt-report/) describes the envisioned solution and remaining improvements; the [application README](weathergpt-app/README.md) contains further technical details.

## View the presentation website

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory outputs/weathergpt-site
```

Open http://127.0.0.1:8765/. The presentation website is separate from the operational application.

Credentials, local databases, dependencies, build outputs and temporary development files are excluded from version control. A fresh clone starts without saved farm records or API credentials.
