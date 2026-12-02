# WeatherGPT application design

Mode: operational application, retaining the established WeatherGPT typography and cobalt/paper identity. Earlier presentation files remain unchanged.

Audience: student presenting a desktop farmer-assistance prototype and a reviewer inspecting evidence.

Visual intent: readable operational workspace, with sensors and calculations taking priority over decorative motion. One page title, quiet panels, explicit simulation labels, and no decorative farm drawing or repeated overview metrics. Motion is limited to loading feedback and brief control feedback, respecting reduced-motion preferences.

Outfit headings and DM Sans body. Local font files retain their OFL license files under frontend/assets. CSS variables in frontend/style.css are the source of truth for colors, spacing and radii.

Navigation: Field combines soil-moisture readings and live Open-Meteo weather. Ask contains question entry and results. Records combines saved analyses and irrigation plans. Sources holds reference documents. Settings contains the model connection. Farm editing is reached from Field.

Primary information: moisture at two depths, the selected forecast, irrigation quantity, the research explanation and actionable errors. Reading timestamps, CSV import, farm coefficients, calculation assumptions, source passages, research logs and model usage are expandable. The data and capabilities remain available without dominating the default screens.

Records use a comparison table rather than a grid of repeated cards. Sources use simple rows. Settings has one key field and one primary action: connect a newly entered key or test the saved key. Empty space is intentional; do not refill it with generic captions, illustrations or duplicate summaries.

All visual statuses correspond to application state. The research trace displays actual executed stages rather than fabricated thinking. Only the two soil-moisture probes are simulated. New analyses require live weather; forecast failure must never trigger a synthetic fallback. Historical synthetic snapshots retain their original labels. UI credentials are stored locally with Windows user-scoped DPAPI encryption and restored after restarts; source content is rendered as text, with official search-suggestion HTML isolated in a sandboxed iframe.
