/* Original, purpose-driven 3D illustrations. Semantic content and controls live in HTML. */
(() => {
  'use strict';
  if (!window.THREE || !window.weatherExperience) return;
  const T = window.THREE;
  const ink = '#152338', blue = '#234bdf', pale = '#d4e3ff', white = '#ffffff';
  let state = window.weatherExperience.getState();
  const engines = [];

  function makeEngine(host, parent, frustum = 6.4) {
    const renderer = new T.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'low-power', preserveDrawingBuffer: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
    renderer.outputColorSpace = T.SRGBColorSpace;
    renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.22;
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap;
    renderer.domElement.setAttribute('aria-hidden', 'true'); host.appendChild(renderer.domElement);
    const scene = new T.Scene();
    const camera = new T.PerspectiveCamera(34, 1, .1, 100);
    camera.position.set(0, 1.6, 11); camera.lookAt(0, .15, 0);
    scene.add(new T.HemisphereLight(0xffffff, 0x6a87b2, 2.6));
    const key = new T.DirectionalLight(0xfff5e8, 3.5); key.position.set(-4, 7, 8); key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024); Object.assign(key.shadow.camera, { left: -6, right: 6, top: 6, bottom: -5, near: .1, far: 25 }); key.shadow.bias = -.0005; key.shadow.normalBias = .035; scene.add(key);
    const fill = new T.DirectionalLight(0x9cbaff, 2.5); fill.position.set(5, 1, -3); scene.add(fill);
    const floor = new T.Mesh(new T.PlaneGeometry(24, 24), new T.ShadowMaterial({ color: 0x376399, opacity: .14 }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -2.1; floor.receiveShadow = true; scene.add(floor);
    const engine = { renderer, scene, camera, visible: false, frame: 0, clock: 0, last: 0, update: () => {}, live: true };
    const resize = () => {
      const { width, height } = host.getBoundingClientRect(); if (!width || !height) return;
      renderer.setSize(width, height, false); camera.aspect = width / height;
      camera.position.z = Math.max(9.5, frustum / (2 * Math.tan(T.MathUtils.degToRad(17)) * camera.aspect));
      camera.updateProjectionMatrix(); engine.draw();
    };
    engine.draw = () => { if (engine.live && !engine.frame) engine.frame = requestAnimationFrame(render); };
    function render(now) {
      engine.frame = 0;
      if (!engine.live || document.hidden) return;
      const moving = engine.visible && !state.paused && !state.reduced;
      const delta = Math.min(.035, engine.last ? (now - engine.last) / 1000 : .016); engine.last = now;
      if (moving) engine.clock += delta;
      engine.update(engine.clock, delta, moving); renderer.render(scene, camera);
      if (moving) engine.draw();
    }
    new ResizeObserver(resize).observe(host);
    new IntersectionObserver(entries => { engine.visible = entries[0].isIntersecting; engine.last = 0; if (engine.visible) engine.draw(); }, { rootMargin: '80px' }).observe(host);
    renderer.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); engine.live = false; parent.classList.remove('has-webgl'); });
    renderer.domElement.addEventListener('webglcontextrestored', () => { engine.live = true; parent.classList.add('has-webgl'); engine.draw(); });
    parent.classList.add('has-webgl'); resize(); engines.push(engine); return engine;
  }
  const material = (color, extra = {}) => new T.MeshPhysicalMaterial({ color, roughness: .32, metalness: .08, clearcoat: .45, clearcoatRoughness: .2, ...extra });
  function mesh(parent, geometry, mat, x = 0, y = 0, z = 0) { const m = new T.Mesh(geometry, mat); m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true; parent.add(m); return m; }
  function roundedGeometry(w, h, d, r = .18) {
    const s = new T.Shape(); const x = -w / 2, y = -h / 2;
    s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r); s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
    const g = new T.ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelThickness: .045, bevelSize: .045, bevelSegments: 3, curveSegments: 12 }); g.translate(0, 0, -d / 2); return g;
  }
  function plate(parent, w, h, d, mat, x = 0, y = 0, z = 0, radius = .18) { return mesh(parent, roundedGeometry(w, h, d, radius), mat, x, y, z); }
  function tube(parent, points, mat, radius = .045) { const curve = new T.CatmullRomCurve3(points.map(p => new T.Vector3(...p))); const line = mesh(parent, new T.TubeGeometry(curve, 40, radius, 8, false), mat); return { curve, line }; }
  function texture(w, h, draw) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; const ctx = c.getContext('2d'); draw(ctx, w, h);
    const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4; return tex;
  }
  function fillRound(ctx, x, y, w, h, radius, color) { ctx.fillStyle = color; ctx.beginPath(); ctx.roundRect(x, y, w, h, radius); ctx.fill(); }
  function label(parent, text, w, h, x, y, z, color = ink, bg = white) {
    const tex = texture(768, Math.round(768 * h / w), (ctx, width, height) => {
      ctx.fillStyle = bg; ctx.fillRect(0, 0, width, height); ctx.fillStyle = color;
      const words = text.split('\n'); const fontSize = Math.floor(Math.min(width / (Math.max(...words.map(t => t.length)) * .58), height / (words.length * 1.55)));
      ctx.font = `500 ${fontSize}px Outfit, "Nirmala UI", sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; words.forEach((word, i) => ctx.fillText(word, width / 2, height / 2 + (i - (words.length - 1) / 2) * fontSize * 1.25));
    });
    return mesh(parent, new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: tex, toneMapped: false }), x, y, z + .055);
  }
  function cloud(parent, x = 0, y = 0, scale = 1) {
    const group = new T.Group(); group.position.set(x, y, 0); group.scale.setScalar(scale); parent.add(group);
    const mat = material('#f8fbff', { roughness: .42, metalness: 0, clearcoat: .2 });
    [[-.9, -.06, 0, .54], [-.42, .2, 0, .68], [.28, .35, -.03, .8], [.96, -.03, .05, .55], [0, -.23, .16, .65]].forEach(([a,b,c,r]) => { const s = mesh(group, new T.SphereGeometry(r, 40, 28), mat, a, b, c); s.scale.set(1.12, 1, .85); });
    return group;
  }

  function buildWeather() {
    const host = document.querySelector('#weather-scene');
    const engine = makeEngine(host, document.querySelector('.weather-experience'), 5.7);
    const world = new T.Group(); engine.scene.add(world); world.position.y = .65;
    const c = cloud(world, .25, .45, .87);
    const sun = new T.Group(); sun.position.set(-1.05, 1.02, -.42); world.add(sun);
    mesh(sun, new T.SphereGeometry(.71, 44, 32), material('#ffc86c', { roughness: .3, emissive: '#e99930', emissiveIntensity: .08 }));
    const rayMat = material('#f5b963');
    for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2; const ray = mesh(sun, new T.CapsuleGeometry(.035, .18, 4, 8), rayMat, Math.cos(a) * .97, Math.sin(a) * .97, 0); ray.rotation.z = a - Math.PI / 2; }
    const rain = new T.Group(); world.add(rain); const drops = [];
    const dropMat = material('#69a5e9', { metalness: .25, roughness: .18 });
    for (let i = 0; i < 22; i++) { const p = mesh(rain, new T.SphereGeometry(.034, 10, 8), dropMat, Math.sin(i * 2.39) * 1.18 + .2, 0, Math.cos(i * 2.39) * .3 + .08); p.scale.y = 3.7; p.rotation.z = -.17; p.userData.phase = i / 22; drops.push(p); }
    const wind = new T.Group(); world.add(wind);
    const windMat = material('#a9c7f3', { roughness: .4 });
    [-.26, -.56].forEach((y, i) => tube(wind, [[-1.55, y, -.12], [-.7, y + .12, .04], [.4, y - .1, .05], [1.5, y + .12, .12]], windMat, .018));
    let tilt = 0, velocity = 0, target = 0, down = null;
    host.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse' || state.paused || state.reduced) return; down = e.clientX; host.setPointerCapture(e.pointerId); });
    host.addEventListener('pointermove', e => { if (down !== null) { target = Math.max(-.55, Math.min(.55, (e.clientX - down) * .006)); engine.draw(); } });
    const release = () => { down = null; target = 0; engine.draw(); };
    host.addEventListener('pointerup', release); host.addEventListener('pointercancel', release);
    let mood = 1;
    engine.update = (t, dt, moving) => {
      if (moving) { velocity += ((target - tilt) * 100 - velocity * 10) * dt; tilt += velocity * dt; mood += (state.period - mood) * Math.min(1, dt * 7); } else { mood = state.period; }
      world.rotation.y = tilt; c.rotation.z = Math.sin(t * .55) * .025;
      c.position.x = .25 + Math.sin(mood * 1.7) * .14; c.position.y = .45 + Math.sin(t * .7) * .045;
      sun.scale.setScalar(1 - .2 * Math.min(mood, 1)); sun.position.x = -1.05 - .18 * mood; sun.rotation.z = t * .045;
      sun.visible = state.period !== 2; rain.visible = state.period === 1; wind.visible = state.period !== 0;
      drops.forEach(p => { p.position.y = .1 - ((p.userData.phase + t * .45) % 1) * 1.4; });
      wind.position.x = Math.sin(t * .6) * .16;
    };
    engine.draw();
  }

  document.addEventListener('weather-experience-change', e=>{state=e.detail;engines.forEach(engine=>{if(engine.visible)engine.draw();});});
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)engines.forEach(engine=>{engine.last=0;if(engine.visible)engine.draw();});});
  document.fonts.ready.then(()=>{
    try{buildWeather();}catch(error){document.querySelector('.weather-experience').classList.remove('has-webgl');console.warn('Weather illustration unavailable; the forecast remains readable.',error.message);}

  });
})();
