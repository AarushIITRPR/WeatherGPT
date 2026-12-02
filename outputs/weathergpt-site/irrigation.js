/* Irrigation film: photographic plates, rooted crop motion and live water. */
(() => {
  'use strict';
  const host = document.querySelector('#irrigation-art');
  const story = document.querySelector('#demo');
  const T = window.THREE;
  if (!host || !T) return;
  let state = window.weatherExperience.getState();
  let renderer;
  try { renderer = new T.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'low-power' }); }
  catch { return; }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
  renderer.setClearColor(0xeff5fc, 0);
  renderer.domElement.setAttribute('aria-hidden', 'true');
  host.append(renderer.domElement);
  const scene = new T.Scene();
  const camera = new T.OrthographicCamera(0, 1, 1, 0, .1, 2000);
  camera.position.z = 1000;
  scene.add(new T.AmbientLight(0xeaf2ff, 2.2));
  const key = new T.DirectionalLight(0xffefc9, 3.2); key.position.set(-100, 700, 700); scene.add(key);
  const fill = new T.DirectionalLight(0xa9cdff, 1.5); fill.position.set(600, 300, 350); scene.add(fill);
  let width = 1, height = 1, visible = false, live = true, frame = 0, last = 0, clock = 0;
  let current = state.step, previous = current, transition = 1, waterOn = true, waterStrength = 1;
  let pointer = 0, pointerTarget = 0, pointerVelocity = 0, dragging = null;
  const planes = [], rectangles = [];
  const vertex = `varying vec2 vUv; void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
  const fragment = `
    precision highp float;
    varying vec2 vUv;
    uniform sampler2D image;
    uniform vec4 crop;
    uniform float time, kind, opacity, pointer, water;
    float gate(float a,float b,float c,float d,float x){return smoothstep(a,b,x)*(1.-smoothstep(c,d,x));}
    void main(){
      vec2 uv=vUv;
      float wind=sin(time*.95-uv.x*3.)*.72+sin(time*1.6-uv.x*5.)*.18+sin(time*.37)*.1;
      if(kind<.5){
        float tip=gate(.34,.40,.84,.92,uv.y)*smoothstep(.34,.80,uv.y)*gate(.015,.07,.95,.995,uv.x);
        uv.x+=(wind*.018+pointer*.004)*tip;
        uv.y+=sin(time*.95-uv.x*3.)*.003*tip;
      }
      // Check and Decide keep the entire photographic plate still; only water moves.
      vec2 sampleUv=crop.xy+uv*crop.zw;
      vec4 color=texture2D(image,sampleUv);
      float edge=gate(0.,.045,.955,1.,vUv.x)*gate(0.,.045,.94,1.,vUv.y);
      gl_FragColor=vec4(color.rgb,color.a*edge*opacity);
    }`;
  const sources = ['ask-crop.png', 'chamber-reference.png', 'decide-farmer.png'];
  const loader = new T.TextureLoader();
  sources.forEach((source, index) => {
    const uniforms = {
      image: { value: null }, crop: { value: index === 1 ? new T.Vector4(.470,.088,.376,.855) : new T.Vector4(0,0,1,1) },
      kind: { value: index }, time: { value: 0 }, opacity: { value: index === current ? 1 : 0 }, pointer: { value: 0 }, water: { value: 1 }
    };
    const material = new T.ShaderMaterial({ uniforms, vertexShader: vertex, fragmentShader: fragment, transparent: true, depthTest: false, depthWrite: false, toneMapped: false });
    const plane = new T.Mesh(new T.PlaneGeometry(1, 1), material); plane.renderOrder = index; plane.visible = false;
    plane.userData.loaded = false; planes.push(plane); scene.add(plane);
    loader.load(`assets/irrigation/${source}`, texture => {
      texture.minFilter = T.LinearFilter; texture.magFilter = T.LinearFilter;
      uniforms.image.value = texture; plane.userData.loaded = true;
      if (index === current) host.classList.add('has-webgl'); draw();
    }, undefined, () => { plane.userData.loaded = false; if (index === current) host.classList.remove('has-webgl'); });
  });

  function lineSystem(count, color, opacity) {
    const positions = new Float32Array(count*6);
    const geometry = new T.BufferGeometry(); geometry.setAttribute('position',new T.BufferAttribute(positions,3));
    const material = new T.LineBasicMaterial({color,transparent:true,opacity,depthTest:false,depthWrite:false});
    const mesh=new T.LineSegments(geometry,material);mesh.renderOrder=7;scene.add(mesh);
    return {count,positions,geometry,material,mesh};
  }
  const rain=lineSystem(235,0x658cae,.55);
  const rainLight=lineSystem(135,0xffffff,.80);
  const irrigation=lineSystem(460,0x5b95c0,.70);
  const irrigationLight=lineSystem(270,0xffffff,.90);
  const splashes=lineSystem(65,0xbee7ff,.8);
  const random = n => { const f = Math.sin(n*127.1+311.7)*43758.5453; return f-Math.floor(f); };
  function put(system,i,x,y,x2,y2,z=20){const a=i*6;system.positions[a]=x;system.positions[a+1]=y;system.positions[a+2]=z;system.positions[a+3]=x2;system.positions[a+4]=y2;system.positions[a+5]=z;}
  function updateRain(system,t,rect,alpha,offset) {
    system.mesh.visible=alpha>.001;system.material.opacity=alpha*(offset ? .9:.55);if(!system.mesh.visible)return;
    for(let i=0;i<system.count;i++){
      const seed=i+offset, progress=(random(seed+5)+t*(.64+random(seed+10)*.36))%1;
      const u=.1+random(seed+11)*.79-progress*.026;
      const v=.64-progress*.43;
      const x=rect.x+u*rect.w,y=rect.y+v*rect.h;
      const length=rect.h*(.012+random(seed+4)*.025);
      put(system,i,x,y,x+length*.13,y+length);
    }
    system.geometry.attributes.position.needsUpdate=true;
  }
  function nozzle(t) {
    return {x:.421,y:.644};
  }
  function updateWater(system,t,rect,alpha,offset) {
    system.mesh.visible=alpha>.001;system.material.opacity=alpha*(offset?.92:.63);if(!system.mesh.visible)return;
    const origin=nozzle(t);
    for(let i=0;i<system.count;i++){
      const seed=i+offset,p=(random(seed+3)+t*(.53+random(seed+9)*.15))%1;
      const spread=(random(seed+8)-.5)*.055;
      const x=origin.x+p*(.30+spread);
      const y=origin.y+.032*p-.20*p*p+spread*p*p;
      const q=Math.max(0,p-.008-random(seed+1)*.011);
      const x2=origin.x+q*(.30+spread);
      const y2=origin.y+.032*q-.20*q*q+spread*q*q;
      put(system,i,rect.x+x*rect.w,rect.y+y*rect.h,rect.x+x2*rect.w,rect.y+y2*rect.h);
    }
    system.geometry.attributes.position.needsUpdate=true;
  }
  function updateSplashes(t,rect,alpha) {
    splashes.mesh.visible=alpha>.001;splashes.material.opacity=alpha*.7;if(!splashes.mesh.visible)return;
    for(let i=0;i<splashes.count;i++){
      const p=(random(i+72)+t*1.1)%1,origin=.69+random(i+6)*.09;
      const u=origin+(random(i+8)-.5)*.055*p,v=.46+Math.sin(p*Math.PI)*.031-p*.024;
      put(splashes,i,rect.x+u*rect.w,rect.y+v*rect.h,rect.x+(u+.001)*rect.w,rect.y+(v+.004)*rect.h);
    }
    splashes.geometry.attributes.position.needsUpdate=true;
  }

  function resize() {
    const rect=host.getBoundingClientRect();if(!rect.width||!rect.height)return;
    width=rect.width;height=rect.height;renderer.setSize(width,height,false);
    camera.right=width;camera.top=height;camera.updateProjectionMatrix();
    const checkHeight=Math.min(height*.98,width/ .79*.94), checkWidth=checkHeight*.782;
    const fieldSize=Math.min(width*1.04,height*1.15);
    const farmerSize=Math.min(width*1.03,height*1.13);
    rectangles[0]={x:(width-fieldSize)/2,y:(height-fieldSize)/2+height*.025,w:fieldSize,h:fieldSize};
    rectangles[1]={x:(width-checkWidth)/2,y:(height-checkHeight)/2+height*.015,w:checkWidth,h:checkHeight};
    rectangles[2]={x:(width-farmerSize)/2,y:(height-farmerSize)/2+height*.055,w:farmerSize,h:farmerSize};
    draw();
  }
  function draw(){if(live&&!frame&&!document.hidden)frame=requestAnimationFrame(render);}
  function render(now){
    frame=0;if(!live||document.hidden||!visible)return;
    const dt=Math.min(.035,last?(now-last)/1000:.016);last=now;
    const moving=!state.paused&&!state.reduced;
    if(moving){clock+=dt;transition=Math.min(1,transition+dt/.7);pointerVelocity+=((pointerTarget-pointer)*100-pointerVelocity*10)*dt;pointer+=pointerVelocity*dt;waterStrength+=(Number(waterOn)-waterStrength)*Math.min(1,dt*7);}
    else{transition=1;pointer=0;pointerVelocity=0;waterStrength=Number(waterOn);}
    const ease=1-Math.pow(1-transition,3),weights=[0,0,0];weights[current]=ease;if(previous!==current)weights[previous]=1-ease;
    planes.forEach((plane,i)=>{
      const weight=weights[i],r=rectangles[i];if(!r)return;
      plane.visible=weight>.001&&plane.userData.loaded;
      const scale=1+(1-weight)*.06;
      plane.scale.set(r.w*scale,r.h*scale,1);
      plane.position.set(r.x+r.w/2+(i===current?1:-1)*(1-weight)*width*.065,r.y+r.h/2,0);
      const u=plane.material.uniforms;u.opacity.value=weight;u.time.value=clock;u.pointer.value=pointer;u.water.value=waterStrength;
    });
    if(rectangles[1]){updateRain(rain,clock,rectangles[1],weights[1],0);updateRain(rainLight,clock,rectangles[1],weights[1],402);}
    if(rectangles[2]){
      const flow=weights[2]*waterStrength;
      updateWater(irrigation,clock,rectangles[2],flow,0);updateWater(irrigationLight,clock,rectangles[2],flow,604);updateSplashes(clock,rectangles[2],flow);
    }
    renderer.render(scene,camera);
    if(moving)draw();
  }
  document.querySelectorAll('[data-soil]').forEach(button=>button.addEventListener('click',()=>{
    waterOn=button.dataset.soil==='needs-water';
    document.querySelectorAll('[data-soil]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
    document.querySelector('#soil-caption').textContent=waterOn?'If irrigation is needed':'Moist soil · Wait and reassess';
    host.setAttribute('aria-label',waterOn?'Water flows from the farmer’s hose onto the wheat if irrigation is needed.':'The soil is already moist. Watering has stopped while the farmer waits and reassesses.');
    draw();
  }));
  host.addEventListener('pointermove',event=>{
    if(event.pointerType!=='mouse'||state.paused||state.reduced)return;
    const rect=host.getBoundingClientRect();pointerTarget=Math.max(-1,Math.min(1,(event.clientX-rect.left)/rect.width*2-1));draw();
  });
  host.addEventListener('pointerleave',()=>{if(dragging===null){pointerTarget=0;draw();}});
  host.addEventListener('pointerdown',event=>{if(event.pointerType!=='mouse'||state.paused||state.reduced)return;dragging=event.pointerId;host.setPointerCapture(event.pointerId);});
  function release(){dragging=null;pointerTarget=0;draw();}
  host.addEventListener('pointerup',release);host.addEventListener('pointercancel',release);host.addEventListener('lostpointercapture',release);
  document.addEventListener('weather-experience-change',event=>{
    state=event.detail;
    if(state.step!==current){previous=current;current=state.step;transition=story.classList.contains('instant-scene')?1:0;host.classList.toggle('has-webgl',Boolean(planes[current]?.userData.loaded));}
    if(visible)draw();
  });
  new ResizeObserver(resize).observe(host);
  new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;last=0;if(visible)draw();else if(frame){cancelAnimationFrame(frame);frame=0;}},{rootMargin:'0px'}).observe(host);
  document.addEventListener('visibilitychange',()=>{last=0;if(document.hidden&&frame){cancelAnimationFrame(frame);frame=0;}else if(visible)draw();});
  renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();live=false;if(frame)cancelAnimationFrame(frame);frame=0;host.classList.remove('has-webgl');});
  renderer.domElement.addEventListener('webglcontextrestored',()=>{live=true;host.classList.toggle('has-webgl',Boolean(planes[current]?.userData.loaded));draw();});
  resize();
})();
