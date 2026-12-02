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

Install **Git, Python and Node.js with npm**, then clone the project. Internet access is required for weather and AI features.

```powershell
git clone https://github.com/AarushIITRPR/WeatherGPT.git
cd WeatherGPT/weathergpt-app
```

### 2. Start WeatherGPT

On Windows, run the setup script to install dependencies, build the frontend and start the server:

```powershell
.\start.ps1
```

Keep the terminal open and visit **http://127.0.0.1:8780/**. For later sessions, run `python run.py`. See the [application README](weathergpt-app/README.md) for manual setup.

### 3. Create and connect your Groq API key

Sign in at [Groq API Keys](https://console.groq.com/keys), select **Create API Key**, then paste it into WeatherGPT's **Settings → Groq API key → Connect and verify**.

The same key enables GPT-OSS-120B research and Whisper dictation. Windows encrypts and restores it after restarts. Keep it private; weather needs no key. Each analysis may use several requests within your [Groq usage limits](https://console.groq.com/docs/rate-limits).

### 4. Set up the field

Open **Field → Edit farm**, enter the location, coordinates, crop, stage, area and irrigation method, then **Save farm profile**. Forecasts use the coordinates. Check **Soil & water parameters** and pump flow; changing the crop name does not update these assumptions automatically.

### 5. Supply simulated soil-moisture readings

Under **Field → Soil moisture**, adjust both root-zone sliders or choose **Dry**, **Moist** or **Wet**, then **Save readings**. Values are % VWC. **Reading time & CSV import** supports imported observations; readings must be no more than 24 hours old for quantity estimates.

### 6. Check the live forecast

Review rainfall, the hourly chart and retrieval time under **Live weather**. Use **Refresh** if needed. Open-Meteo supplies real forecasts; analysis pauses if weather data are unavailable or incomplete.

### 7. Add relevant literature if needed

In **Sources**, optionally add a public webpage or PDF using **Add source**. Select **Index source** to extract text and **Read passages** to inspect it. The agent can also discover documents; check that sources apply to your crop and region.

### 8. Ask an irrigation question

Open **Ask**, select English or Hindi, and enable **Include literature research**. Type, dictate or upload audio—for example, “Should I irrigate this field, how much, and when?” Review the text and click **Analyse field**. Dictation fills the box without submitting automatically.

### 9. Review the result and its evidence

Check the decision, water depth, whole-field litres and pump time. Expand **Water balance & assumptions** and inspect the **Research explanation** and citations. If research fails, check the displayed error; rate limits require waiting, not re-entering the key.

### 10. Save, revisit and compare

Reopen results in **Records → Analyses** or download their JSON. Use **Save irrigation plan** to record a date and note; plans do not control a pump. Change moisture readings and repeat to compare results. Stop the server with **Ctrl+C**; saved records remain available.

## Project scope

The complete design aims to derive crop requirements from reviewed literature before calculation. In this implementation, literature research supplies evidence-linked explanations, while the calculator still uses the saved farm parameters. Automatically passing validated literature-derived parameters into the calculation remains integration work. Sensors are simulated, and results are not field-validated irrigation prescriptions. The [project report](outputs/weathergpt-report/) describes the envisioned solution and remaining improvements; the [application README](weathergpt-app/README.md) contains further technical details.

## View the presentation website

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory outputs/weathergpt-site
```

Open http://127.0.0.1:8765/. The presentation website is separate from the operational application.

Credentials, local databases, dependencies, build outputs and temporary development files are excluded from version control. A fresh clone starts without saved farm records or API credentials.
