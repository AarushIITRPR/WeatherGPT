/* WeatherGPT is an explanatory prototype. All example forecasts and replies are authored, not live. */
(() => {
  'use strict';
  const $ = s => document.querySelector(s);
  const $$ = s => [...document.querySelectorAll(s)];
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const state = { paused: reduce.matches, period: 1, activity: 'irrigate', step: 0, language: 'en', layer: 0, progress: 0 };
  const dispatch = () => document.dispatchEvent(new CustomEvent('weather-experience-change', { detail: { ...state, reduced: reduce.matches } }));
  window.weatherExperience = { getState: () => ({ ...state, reduced: reduce.matches }) };

  function updateMotion() {
    document.body.classList.toggle('paused', state.paused);
    document.documentElement.classList.toggle('paused', state.paused);
    $('#motion-control').setAttribute('aria-pressed', String(state.paused));
    $('#motion-control').disabled = reduce.matches;
    $('#motion-label').textContent = reduce.matches ? 'Reduced motion' : state.paused ? 'Play motion' : 'Pause motion';
    if (state.paused) $$('.demo-panel').forEach(el => el.getAnimations().forEach(a => a.finish()));
    dispatch();
  }
  $('#motion-control').addEventListener('click', () => { state.paused = !state.paused; updateMotion(); });
  reduce.addEventListener('change', () => { state.paused = reduce.matches; updateMotion(); });

  const periods = [
    { time: 'Morning · 8–11 am', title: 'A window\nto check.', fallback: 'Drier\nmorning' },
    { time: 'Afternoon · 2–5 pm', title: 'Rain changes\nthe plan.', fallback: 'Rain\n2–5 pm' },
    { time: 'Evening · after 5 pm', title: 'Conditions\ncan change.', fallback: 'Recheck\nconditions' }
  ];
  $$('[data-period]').forEach(button => button.addEventListener('click', () => {
    state.period = Number(button.dataset.period);
    const period = periods[state.period];
    $$('[data-period]').forEach(b => { const chosen = b === button; b.classList.toggle('selected', chosen); b.setAttribute('aria-pressed', String(chosen)); });
    $('#weather-time').textContent = period.time;
    $('#weather-condition').textContent = period.title;
    $('#weather-fallback span').textContent = period.fallback;
    dispatch();
  }));

  const examples = {
    irrigate: {
      en: { question: '“Should I irrigate my field tomorrow?”', context: 'The app considers the farm’s location, crop and planned irrigation. It asks about soil moisture when that information is needed.', check: 'Likely rain is only part of the picture.', evidence: [['2–5 pm', 'Rain is expected'], ['Soil moisture', 'Needs a field check'], ['Crop needs', 'Need local context']], answer: 'Check the soil before watering.', explanation: 'Rain is expected in the afternoon. If the soil is already moist, you may be able to delay irrigation and reassess after the rain.', condition: 'Rainfall forecasts alone cannot establish how much water a crop needs. Check root-zone moisture, crop stage and local guidance.' },
      hi: { answer: 'सिंचाई से पहले मिट्टी की नमी जाँचें।', explanation: 'दोपहर में बारिश की संभावना है। यदि मिट्टी में पहले से नमी है, तो सिंचाई टालकर बारिश के बाद स्थिति दोबारा देख सकते हैं।', condition: 'केवल मौसम का अनुमान फसल की पानी की आवश्यकता नहीं बताता। जड़ों के पास की नमी, फसल की अवस्था और स्थानीय सलाह जाँचें।' }
    }
  };
  let panelAnimation = null;
  let utterance = null;
  function stopSpeech() {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    utterance = null;
    $('#listen-answer').textContent = 'Listen to reply';
    $('#speech-status').textContent = '';
  }
  function renderDemo(animate = true) {
    stopSpeech();
    const d = examples[state.activity].en;
    const translated = state.language === 'hi' ? examples[state.activity].hi : d;
    const panel = $('#demo-panel');
    const inFlight = panelAnimation?.playState === 'running';
    const currentTransform = inFlight ? getComputedStyle(panel).transform : 'translateY(20px)';
    const currentOpacity = inFlight ? getComputedStyle(panel).opacity : '.35';
    panelAnimation?.cancel();
    panel.lang = state.step === 2 ? state.language : 'en';
    $('#forecast-evidence').hidden = state.step !== 1;
    $('#answer-condition').hidden = state.step !== 2;
    $('#answer-tools').hidden = state.step !== 2;
    $('#soil-choice').hidden = state.step !== 2;
    $('#demo').dataset.scene = String(state.step);
    $('#demo').classList.toggle('instant-scene', !animate || state.paused || reduce.matches);
    $('#irrigation-art').setAttribute('aria-label', ['A rooted wheat crop sways gently in the wind.', 'Rain falls inside the selected glass weather chamber. The crop and chamber remain still.', 'Water flows from a farmer’s hose when irrigation is needed. Choose Already moist to see watering stop.'][state.step]);
    $('#demo-explanation').hidden = state.step === 1;
    $('#demo-speaker').textContent = ['The farmer asks', 'WeatherGPT checks the context', state.language === 'hi' ? 'WeatherGPT का उत्तर' : 'WeatherGPT explains'][state.step];
    $('#demo-stage-title').textContent = state.step === 0 ? d.question : state.step === 1 ? d.check : translated.answer;
    $('#demo-explanation').textContent = state.step === 0 ? d.context : translated.explanation;
    $('#answer-condition').textContent = translated.condition;
    $('#forecast-evidence').replaceChildren(...d.evidence.map(([value, label]) => {
      const item = document.createElement('div'); item.className = 'evidence-item';
      const strong = document.createElement('strong'); strong.textContent = value;
      const span = document.createElement('span'); span.textContent = label;
      item.append(strong, span); return item;
    }));
    $$('[data-step]').forEach(b => { if (Number(b.dataset.step) === state.step) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
    $('#demo-next span:first-child').textContent = ['See the forecast', 'See WeatherGPT’s reply', 'Replay this question'][state.step];
    $('#demo-next span:last-child').textContent = state.step === 2 ? '↺' : '→';
    $('#language-toggle').textContent = state.language === 'en' ? 'हिन्दी में पढ़ें' : 'Read in English';
    $('#language-toggle').lang = state.language === 'en' ? 'hi' : 'en';
    if (animate && !state.paused && !reduce.matches) {
      panelAnimation = panel.animate([{ opacity: currentOpacity, transform: currentTransform }, { opacity: 1, transform: 'translateY(0)' }], { duration: 240, easing: 'cubic-bezier(.23,1,.32,1)' });
    }
    dispatch();
  }
  function alignDemo(animate) {
    const panelTop = $('#demo').getBoundingClientRect().top;
    if (Math.abs(panelTop) > 4) window.scrollTo({ top: window.scrollY + panelTop, behavior: animate && !state.paused && !reduce.matches ? 'smooth' : 'instant' });
  }
  $$('[data-step]').forEach(button => button.addEventListener('click', e => { state.step = Number(button.dataset.step); renderDemo(e.detail !== 0); alignDemo(e.detail !== 0); }));
  $('#demo-next').addEventListener('click', e => { state.step = (state.step + 1) % 3; renderDemo(e.detail !== 0); alignDemo(e.detail !== 0); });
  $('#language-toggle').addEventListener('click', e => { state.language = state.language === 'en' ? 'hi' : 'en'; renderDemo(e.detail !== 0); alignDemo(e.detail !== 0); });
  $('#listen-answer').addEventListener('click', () => {
    if (utterance) { stopSpeech(); return; }
    if (!('speechSynthesis' in window)) { $('#speech-status').textContent = 'Speech playback is not available in this browser. The complete reply is shown above.'; return; }
    const voices = window.speechSynthesis.getVoices();
    const voice = voices.find(v => v.lang.toLowerCase().startsWith(state.language));
    if (!voice) { $('#speech-status').textContent = state.language === 'hi' ? 'No Hindi voice is installed on this device. You can read the complete Hindi reply above.' : 'An English voice is not available yet on this device. You can read the complete reply above.'; return; }
    const reply = examples[state.activity][state.language];
    const speaking = new SpeechSynthesisUtterance([reply.answer, reply.explanation, reply.condition].join(' '));
    utterance = speaking; speaking.voice = voice; speaking.lang = voice.lang; speaking.rate = .95;
    speaking.onend = () => { if (utterance === speaking) { utterance = null; $('#listen-answer').textContent = 'Listen to reply'; $('#speech-status').textContent = ''; } };
    speaking.onerror = () => { if (utterance === speaking) { utterance = null; $('#listen-answer').textContent = 'Listen to reply'; $('#speech-status').textContent = 'Playback was unavailable. The reply remains readable above.'; } };
    window.speechSynthesis.speak(speaking); $('#listen-answer').textContent = 'Stop listening'; $('#speech-status').textContent = 'Playing with a device voice.';
  });

  const track = $('#tech-track');
  const slides = $$('.tech-slide');
  const layerNames = ['Interface', 'Application API', 'Weather data', 'Guidance and explanation', 'Language and voice', 'Farm records', 'Testing and delivery'];
  let pendingFrame = 0;
  let settleTimer = 0;
  let drag = null;
  function updateLayer() {
    state.progress = Math.max(0, Math.min(6, track.scrollLeft / track.clientWidth));
    const nearest = Math.round(state.progress);
    if (nearest !== state.layer) {
      state.layer = nearest;
      $('#layer-count').textContent = `${String(nearest + 1).padStart(2, '0')} / 07`;
      $$('[data-layer]').forEach(b => { if (Number(b.dataset.layer) === nearest) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
      slides.forEach((slide, i) => { slide.inert = i !== nearest; });
      $('#tech-prev').disabled = nearest === 0; $('#tech-next').disabled = nearest === 6;
    }
    dispatch(); pendingFrame = 0;
  }
  function goLayer(n, animate = true, align = true) {
    const index = Math.max(0, Math.min(6, n));
    track.scrollTo({ left: track.clientWidth * index, behavior: animate && !reduce.matches && !state.paused ? 'smooth' : 'instant' });
    if (align) {
      const chapterTop = $('#technology-experience').getBoundingClientRect().top;
      if (Math.abs(chapterTop) > 4) window.scrollTo({ top: window.scrollY + chapterTop, behavior: animate && !reduce.matches && !state.paused ? 'smooth' : 'instant' });
    }
  }
  track.addEventListener('scroll', () => { if (!pendingFrame) pendingFrame = requestAnimationFrame(updateLayer); clearTimeout(settleTimer); settleTimer = setTimeout(updateLayer, 140); }, { passive: true });
  $('#tech-prev').addEventListener('click', e => goLayer(state.layer - 1, e.detail !== 0));
  $('#tech-next').addEventListener('click', e => goLayer(state.layer + 1, e.detail !== 0));
  $$('[data-layer]').forEach(button => button.addEventListener('click', e => goLayer(Number(button.dataset.layer), e.detail !== 0)));
  track.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft' || e.key === 'Home' || e.key === 'End') {
      e.preventDefault(); goLayer(e.key === 'Home' ? 0 : e.key === 'End' ? 6 : state.layer + (e.key === 'ArrowRight' ? 1 : -1), false);
    }
  });
  track.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'mouse' || e.button !== 0 || e.target.closest('a,button')) return;
    drag = { x: e.clientX, start: track.scrollLeft, pointer: e.pointerId, moved: false };
  });
  track.addEventListener('pointermove', e => {
    if (!drag) return;
    const delta = e.clientX - drag.x;
    if (Math.abs(delta) > 6 && !drag.moved) { drag.moved = true; track.classList.add('dragging'); track.setPointerCapture(e.pointerId); }
    if (drag.moved) { track.scrollLeft = drag.start - delta; }
  });
  function endDrag() {
    if (!drag) return;
    const moved = drag.moved;
    if (track.hasPointerCapture(drag.pointer)) track.releasePointerCapture(drag.pointer);
    drag = null; track.classList.remove('dragging');
    if (moved) goLayer(Math.round(track.scrollLeft / track.clientWidth), true, false);
  }
  track.addEventListener('pointerup', endDrag); track.addEventListener('pointercancel', endDrag); track.addEventListener('lostpointercapture', () => { if (drag) { drag = null; track.classList.remove('dragging'); } });
  track.addEventListener('pointerleave', () => { if (drag && !drag.moved) drag = null; });
  let lastWidth = track.clientWidth;
  new ResizeObserver(() => { if (Math.abs(lastWidth - track.clientWidth) > 1) { lastWidth = track.clientWidth; goLayer(state.layer, false, false); } }).observe(track);
  // Keep direct chapter links useful without changing the historical section anchors.
  const initialLayer = slides.findIndex(slide => `#${slide.id}` === location.hash);
  if (initialLayer >= 0) goLayer(initialLayer, false, false);
  slides.forEach((slide, i) => { slide.inert = i !== state.layer; });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stopSpeech(); });
  renderDemo(false); updateMotion();
  if (location.hash === '#demo') document.fonts.ready.then(() => alignDemo(false));
})();
