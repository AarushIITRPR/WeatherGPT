# WeatherGPT — weather advice for real farm work

A completely new, farmer-focused interactive project showcase. All fonts, scripts and 3D illustrations are local. No API key or build step is required.

## Launch

From the extracted package directory, run:

```sh
python -m http.server 8765 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8765/weathergpt-site/`.

In the original project workspace the URL is `http://127.0.0.1:8765/outputs/weathergpt-site/`.

## Explore

- Choose Morning, Afternoon or Evening to see how an illustrative weather situation changes the spraying context. Drag the 3D weather illustration on a desktop to gently turn it.
- Move through the irrigation-only Ask → Check → Decide story. Ask has crops swaying from fixed roots; Check uses the selected glass-chamber image with falling rain; Decide has an animated hose stream. The crops in Check and Decide remain still.
- In Decide, switch between Needs water and Already moist to start or stop the irrigation stream.
- Read the final reply in English or Hindi. Optional speech uses a matching installed device voice; the complete text is always available.
- Explore seven proposed technology layers with sideways scrolling, touch swiping, mouse dragging, Previous/Next, numbered desktop controls, or the Left/Right/Home/End keys while the chapter region is focused.
- Each technology chapter has floating 3D glass bubbles with locally bundled technology marks. Hover or keyboard focus reveals a name; drag and release for a spring return; click or Enter holds a bubble; Escape releases it.
- Pause motion from the header. Operating-system reduced-motion preferences are respected. 3D rendering pauses offscreen and in hidden tabs.
- If WebGL is unavailable, interactive CSS glass bubbles remain. Without JavaScript, the HTML content, logo buttons and native horizontal chapter scrolling remain available.

## What is implemented

This is a static HTML/CSS/JavaScript concept demonstration with Three.js illustrations. Weather examples and replies are authored examples. There is no live forecast, AI inference, account system, farm database or personalised agricultural advice.

The working application is proposed to use React/TypeScript, FastAPI/Python, Open-Meteo and relevant IMD advisories, reviewed Python rules and a hosted LLM, English/Hindi and Web Speech, PostgreSQL/SQLAlchemy, and Pytest/Playwright/Docker. IMD access and formats, model choice and hosting need validation.

## Source files

- `index.html`: content, semantic structure and seven complete chapters.
- `experience.css`: Outfit / DM Sans, white / blue design system, responsive layouts; all visible HTML text is at least 18px.
- `experience.js`: guided examples, translations, optional speech, motion state and horizontal chapter navigation.
- `scenes.js`: original weather geometry and its render lifecycle.
- `bubbles.css` / `bubbles.js`: the approved light glass-bubble technology screens, custom studio reflections, spring gestures, accessible name labels and CSS fallback.
- `irrigation.css` / `irrigation.js`: the three-scene irrigation showcase, a local crop-displacement shader, falling rain and irrigation particles. Motion pauses when offscreen, hidden or paused globally. These are browser animations, not prerecorded videos.
- `DESIGN.md`: audit and design decisions.
- `REVIEW.md`: verification evidence, repaired issues and limits.
- `brand-spec.md`: asset inventory.

## Libraries and assets

Three.js 0.160.0 is locally bundled under MIT. Outfit and DM Sans are locally bundled under the SIL Open Font License. License files are in `assets/`. The WeatherGPT mark is retained from the existing project. Irrigation scene imagery is locally bundled; its provenance is recorded in `assets/irrigation/README.md`. Technology logo provenance is listed in `assets/technology/sources.json`. Generic LLM, language and speech symbols do not imply a vendor selection.

## Technology references

- React: https://react.dev/learn
- FastAPI: https://fastapi.tiangolo.com/
- Open-Meteo: https://open-meteo.com/en/docs
- Python: https://docs.python.org/3/
- Web Speech: https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API
- PostgreSQL: https://www.postgresql.org/docs/
- Playwright: https://playwright.dev/docs/intro

The former farm-and-layered-tray site is preserved in the workspace at `work/weathergpt-rebuild/site-before-rebuild.zip`.
