# WeatherGPT application

A separate, working desktop prototype for a Societal Needs project. It combines simulated soil-moisture sensors, live Open-Meteo forecasts, a numerical irrigation calculator, and a source-researching language model. The earlier presentation website is unchanged.

## Start on this laptop

Run `start.ps1` from this folder, or run `python run.py` when dependencies and the frontend are already built. Open **http://127.0.0.1:8780/** in a full-width desktop browser.

On Windows:

```powershell
cd "C:\Users\Aarush\Documents\Codex\2026-09-07\https-www-sih-gov-in-sih2026ps\weathergpt-app"
.\start.ps1
```

Node and Python are required. `start.ps1` installs Python dependencies into the local `.deps` directory and builds the frontend if needed. A conventional virtual environment can also be used with `pip install -r requirements.txt` and `python run.py`.

## Connect the model

1. Create a Groq API key at https://console.groq.com/keys and enter it in **Settings → Connect and verify**.
2. Research uses `openai/gpt-oss-120b` with up to four planning calls and one final review. Groq Whisper uses the same key for English and Hindi dictation.
3. On Windows the key is encrypted with DPAPI and restored on startup. For environment-based setup use `MODEL_PROVIDER=groq` and `GROQ_API_KEY`. See `.env.example`.

## Demonstration flow

1. **Field → Edit farm:** set the district, crop, stage, coordinates, area and irrigation method. The live forecast uses the latitude and longitude; editing the district name alone does not move the forecast location. Soil/crop coefficients remain editable assumptions.
2. **Field → Soil moisture:** adjust the two simulated root-zone VWC readings, or choose Dry, Moist or Wet. These presets change only moisture, never the weather.
3. **Live weather:** Open-Meteo supplies the next 48 hourly records, including precipitation and reference evapotranspiration. The irrigation calculation uses the next 24 hours. Forecasts refresh every 15 minutes; Refresh requests an update immediately.
4. Optionally import the soil-moisture CSV under **Reading time & CSV import**. The template includes the two moisture readings, timestamp and simulation flag. No synthetic weather measurements are accepted.
5. **Ask:** ask whether irrigation is needed. The backend fetches a live forecast (with a maximum 15-minute cache) and combines it with the moisture snapshot and configured crop/soil parameters. If the forecast is unavailable or incomplete, the analysis fails without substituting synthetic weather.
6. Review the calculated depth, litres, pump time and research explanation. Assumptions and original passages remain expandable. Save a proposed irrigation plan in Records.
7. Change only the moisture readings and repeat to demonstrate how soil conditions affect the decision under the live forecast. Export a saved analysis as JSON for review.

Historical analyses retain their original weather snapshots and labels, including older simulated-weather runs. New analyses accept only `weather_mode: live`. Synthetic weather fixtures exist only under tests/.

Without a model key the app still runs the calculator. It explicitly labels the result **Calculation only**, never pretends an AI literature review occurred, and does not fabricate citations. Live forecast failure is not silently substituted with simulated weather.

## Implementation

- React frontend, esbuild, local Outfit/DM Sans fonts and Lucide icons.
- FastAPI backend, Pydantic validation, HTTPX external requests.
- SQLite local database at `data/weather.db`, with farm, sensor, forecast, source, analysis and activity records.
- Deterministic irrigation calculator; independent of LLM-generated arithmetic.
- Research agent: a bounded loop that chooses `search`, `open`, or `finish`, followed by a structured explanation. Source documents and questions are treated as untrusted inputs, not system instructions.
- Search: Public Bing RSS discovery and fetched institutional documents. Google Search grounding is disabled because it is not included in the selected Flash models’ free API tier. Search availability and relevance vary. Search snippets are discovery material, not verified numerical guidance.
- Document reader: public text webpages and PDFs under 8 MB / 150 pages. Source text, page numbers, SHA-256 and retrieval time are retained. Public links within documents can be investigated by the agent.
- Retrieval: lexical passage ranking with source diversity. This version does **not** claim semantic embeddings or exhaustive systematic literature review.
- New fetched documents remain `fetched_unreviewed`; they never silently replace numerical farm parameters. A source URL and retrieved passage are not proof of agricultural applicability.
- Model outputs require valid citation IDs. Numerical prose is rejected so displayed irrigation quantities remain the calculator's values. This does not independently prove that a qualitative claim is supported; review the passages.
- English/Hindi answer selection and browser speech playback when an appropriate voice exists. Interface labels are English. Missing voices leave text available.

## Irrigation model and limits

Both moisture readings represent equal halves of the configured root zone. Their average estimates root-zone volumetric water content. The inputs must be hypothetical representative readings; two real probes would require field calibration.

```text
TAW = 1000 × (field capacity − wilting point) × root depth
RAW = TAW × allowable depletion fraction
Current deficit = 1000 × (field capacity − average VWC) × root depth
Crop ET = reference ET0 × supplied crop coefficient
Next-day deficit = current deficit + crop ET − effective forecast rain
Target residual deficit = 20% of TAW
Net depth = relevant deficit − target residual deficit (when triggered)
Gross depth = net depth / supplied irrigation efficiency
Litres = gross depth (mm) × area (ha) × 10,000
Pump minutes = litres / supplied flow (L/min)
```

Percentages are converted to fractions before calculation. Effective forecast rain is assumed to be 80% of forecast amount, bounded by the storage deficit. Rain probability is never multiplied by rainfall amount. Observed rain and previously applied irrigation are not subtracted from current moisture again.

If the current deficit crosses the trigger, forecast rain does not automatically postpone the current need. If only the next-day estimate crosses the trigger, the result calls for a moisture recheck. Readings older than 24 hours suppress quantity output. Default crops supported by the simplified model are wheat, maize and cotton; flooded rice is not supported.

Assumptions: no groundwater/capillary contribution, salinity, spatial variation or calibrated stress-adjusted evapotranspiration. The simulation bounds moisture at wilting point/field capacity and does not represent severe desiccation, ponding or detailed infiltration. The calculation estimates the next 24 hours, not an arbitrary user-specified date or full-season schedule. Sensor temperature and humidity are contextual readings; they are not substituted into a calibrated ET model.

FAO reference: https://www.fao.org/4/x0490e/x0490e0e.htm. The equations are an educational simplification; results have not been compared against a field trial or independently validated CROPWAT run. Output is a prototype estimate, not a field-ready irrigation prescription.

## Persistence and access

This is deliberately a **local single-user demonstration**, not a multi-user hosted service. The server binds to loopback and rejects unexpected Host headers and cross-site writes. There are no accounts, password storage, tenancy controls, automatic pump commands, push alerts or production deployment claims. Use the Docker setup only on localhost as configured. A public release needs authentication, isolation, retention policies and an agricultural review process.

Historical analyses retain complete snapshots even if the farm is later edited or deleted. Completing a planner activity records status only; it does not automatically mutate the sensors. Update the simulated soil-moisture readings explicitly in Field.

## Development and checks

```powershell
npm.cmd install
npm.cmd run build
$env:PYTHONPATH = Join-Path (Get-Location) '.deps'
python -m pytest tests/test_app.py -q
```

If Windows sandbox temporary-directory permissions interfere with pytest, give `--basetemp` a new directory inside `.tmp`.

API documentation: http://127.0.0.1:8780/docs (Swagger may require its CDN resources; use `/openapi.json` for offline inspection).

Optional reproducible container: `docker compose up --build`. Model credentials can be passed through `.env`. The image is supplied but was not executed on this laptop during the build.

## What was verified

- Production frontend build.
- Automated checks for sensor validation, CSV atomicity, soil-water calculations, simulation mass balance, stale-input handling, farm persistence, analysis/export/plan flow, private-address rejection and model citation validation.
- Live Open-Meteo returned 48 hourly records.
- FAO and TNAU documents were actually fetched and their text indexed.
- The real hosted-model analysis requires a user-supplied API key; mocked provider tests verify orchestration but are not proof of the model's real agricultural answer quality.

Model quality, source completeness, free-tier quotas and local agronomic correctness are separate concerns. More processing does not resolve absent local evidence.


## Live model verification — 2026-10-26

Gemini 3.6 Flash completed a full demonstration irrigation analysis, including public literature discovery, evidence review, validated citations and saved output. The final review used high reasoning. Result ID: `b7c8fec8-cead-488c-9cd9-e2cd2cebfe65`. This verifies the integration, not agronomic accuracy or farm calibration.

The planner uses low reasoning for source-selection actions. The final review starts at high reasoning; temporary Google server failures trigger at most two retries, stepping down to medium and low if needed. The saved analysis records the reasoning level actually used. No paid model or billing upgrade is attempted.
