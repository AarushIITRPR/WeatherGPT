# WeatherGPT — a new experience

## Authorization and scope
The user explicitly requested an entirely new website and delegated the design choice to Garden's web-design-engineer skill. This is a greenfield visual implementation replacing the old site at its existing URL. The user has already authorized the design and implementation decisions; no additional design approval is needed. Preserve the old implementation in a dated backup before replacing it.

## Audit of the previous experience
- Hero: poetic headline and farm model do not explain the product. Replace both with a direct farmer-focused purpose statement and a weather-to-action visual.
- Typography: many captions, controls, navigation labels and explanations are 8–13px. Remove decorative labels; set a hard 18px minimum for all visible text, including mobile.
- Conversation: activities, weather bars, question, answer, caution and language controls compete simultaneously. Replace with three explicit steps: farmer question, weather evidence, contextual reply.
- Architecture: seven small layered trays and a dense parallel menu do not teach what the components do. Replace with seven full-width horizontal chapters, one visible at rest, each with one function, its technologies, a meaningful spatial illustration and an implementation sentence.
- Remove ambient farm simulation, fake temperature, time-of-day slider, redundant request trace, ornamental contours, miniature metadata and duplicate slogans.
- Retain purpose, the spraying example, irrigation/harvest alternatives, English/Hindi examples, optional device speech, proposed implementation choices, impact, honest prototype status and existing deep-link targets.
- No analytics, account forms or live service contracts exist. Existing public content anchors (#why, #demo, #technology, #impact) remain valid. No external submission is introduced.

## Design Read
Artifact: interactive academic project showcase.
Audience: course reviewers and people learning how WeatherGPT supports farmers.
Visual language: oversized editorial typography with tactile weather and system diagrams.
Mode: new visual implementation / authorized overhaul.
Visual variance 7: three distinct compositions, no repeating card grid.
Motion intensity 8: one signature horizontal architecture journey; purposeful weather state changes and staged conversation.
Density 2: one question or architectural layer at a time.
Asset dependence 3: the real interactive concept interface and original explanatory geometry carry the story.
Brand fidelity 2: retain WeatherGPT name and recognized mark; replace old palette, typography, layout and motion.

## Positioning
Hero: explain purpose at laptop/projector distance, confident and accessible, two clear areas only.
Demo: explain cause and effect, one large readable conversational beat per screen.
Impact: connect features to societal needs, restrained and factual, three outcomes without fabricated metrics.
Technology: educational walkthrough, energetic spatial transitions, one layer per screen with accessible alternatives to gesture.

## Design system (declared before implementation)
- Custom direction: a weather decision studio. Cinematic spatial transitions support an information-first layout. It is not a reproduction of the old Apple-inspired farm site or an Active Theory brand recreation.
- Colours: cloud #f2f5fa, ink #152338, blue #234bdf, deep blue #10214a, white #ffffff. Weather illustration uses sun #ffc86c and rain #87bff2 as semantic accents.
- Fonts: Outfit variable display; DM Sans variable body; Nirmala UI fallback for Hindi. Local assets, font-display swap.
- Text: 18px minimum; body 22–24px; interface 20px; section headings 48–76px; hero 72–100px desktop and 48–60px mobile.
- Space: 8px grid; 24px mobile and 64px desktop gutters; generous 96–144px section spacing.
- Radius: 12px controls, 28px principal interactive surfaces; circles only for directional buttons.
- Shadows: only dimensional objects/interface surfaces, no repeated floating card grid.
- Motion: --ease-out cubic-bezier(.23,1,.32,1); --ease-in-out cubic-bezier(.77,0,.175,1). Press 160ms; UI state 220ms; explanatory transitions 650ms. Scroll directly controls spatial progress; never move text while users are reading it.
- Accessibility: native horizontal scrolling and scroll snapping, keyboard arrows and buttons, visible focus, live status, min 48px targets, no automatic content advancement, a global motion toggle, reduced-motion support, offscreen rendering pause, useful semantic fallback without WebGL or JS.

## Motion purpose
Weather sculpture: explanation—forecast changes affect the displayed farm decision.
Conversation: state indication—question, evidence and answer are separate understandable stages.
Technology: spatial consistency and explanation—one component moves out as the next component moves into view, with geometry depicting its actual function.
Button feedback: confirms input, 160ms transform.

## Truth and limits
All sample weather and replies are explicitly illustrative. This is a frontend concept, not a live AI assistant. The proposed app uses existing forecasts and models, reviewed rules, source timestamps and uncertainty. IMD access, hosted model and hosting destination remain unconfirmed. No guaranteed pesticide safety or measured savings are claimed.
