/* Real WebGL glass shells + accessible HTML technology marks. No forecast/network calls. */
(() => {
  'use strict';
  const root = document.querySelector('.bubble-experience');
  if (!root || !window.weatherExperience) return;
  const viewport = root.querySelector('.tech-viewport');
  const track = root.querySelector('#tech-track');
  const host = root.querySelector('#tech-scene');
  const finePointer = matchMedia('(hover: hover) and (pointer: fine)');
  let state = window.weatherExperience.getState();
  let visible = false, frame = 0, last = 0, width = 1, height = 1;
  let renderer, scene, camera, shellGeometry, glassMaterial, rimMaterial, shadowMaterial;
  let webglAttempted = false, webglLost = false;
  const layers = [...root.querySelectorAll('.bubble-stage')].map((stage, layer) => ({stage, layer,
    bubbles: [...stage.querySelectorAll('.tech-bubble')].map((button, index) => ({
      button, face: button.querySelector('.bubble-face'), index, layer, x:0, y:0, r:1,
      dx:0, dy:0, vx:0, vy:0, floatX:0, floatY:0, time:index * 2.1,
      scale:1, scaleV:0, tiltX:0, tiltY:0, hover:false, focused:false,
      pinned:false, dismissed:false, drag:null, suppressClick:false, mesh:null, shadow:null
    }))
  }));
  const requestDraw = () => { if (!frame && visible && !document.hidden) frame = requestAnimationFrame(draw); };
  const clamp = (n,a,b) => Math.max(a,Math.min(b,n));

  function reveal(b) {
    b.button.dataset.revealed = String(!b.dismissed && (b.hover || b.focused || b.pinned || !!b.drag));
    b.button.dataset.dismissed = String(b.dismissed);
    b.button.setAttribute('aria-pressed', String(b.pinned));
    b.button.style.zIndex = b.hover || b.focused || b.pinned || b.drag ? '8' : String(b.index+1);
    requestDraw();
  }
  for (const layer of layers) for (const b of layer.bubbles) {
    b.button.addEventListener('pointerenter', () => { if (finePointer.matches) { b.hover=true; b.dismissed=false; reveal(b); } });
    b.button.addEventListener('pointerleave', () => { b.hover=false; b.tiltX=b.tiltY=0; reveal(b); });
    b.button.addEventListener('focus', () => { b.focused=true; b.dismissed=false; reveal(b); });
    b.button.addEventListener('blur', () => { b.focused=false; reveal(b); });
    b.button.addEventListener('click', e => {
      if (b.suppressClick) { b.suppressClick=false; e.preventDefault(); return; }
      b.pinned=!b.pinned; b.dismissed=false;
      if (e.detail===0) { b.scale=1; b.scaleV=0; }
      reveal(b);
    });
    b.button.addEventListener('keydown', e => {
      if (e.key==='Escape') { b.pinned=false; b.dismissed=true; reveal(b); e.stopPropagation(); }
    });
    b.button.addEventListener('pointerdown', e => {
      if (e.button!==0) return;
      b.drag={id:e.pointerId, x:e.clientX, y:e.clientY, startX:b.dx, startY:b.dy, lastX:e.clientX, lastY:e.clientY, lastT:performance.now(), moved:false};
      b.suppressClick=false; b.dismissed=false;
      b.button.setPointerCapture(e.pointerId); b.button.classList.add('is-dragging'); reveal(b);
    });
    b.button.addEventListener('pointermove', e => {
      if (b.drag) {
        const d=b.drag, now=performance.now(), dt=Math.max(.008,(now-d.lastT)/1000);
        if (Math.hypot(e.clientX-d.x,e.clientY-d.y)>5) d.moved=true;
        b.dx=clamp(d.startX+e.clientX-d.x, b.r-b.x+6, width-b.r-b.x-6);
        b.dy=clamp(d.startY+e.clientY-d.y, b.r-b.y+20, height-b.r-b.y-20);
        b.vx=clamp((e.clientX-d.lastX)/dt,-450,450); b.vy=clamp((e.clientY-d.lastY)/dt,-450,450);
        d.lastX=e.clientX;d.lastY=e.clientY;d.lastT=now; requestDraw();
      } else if (finePointer.matches && !state.paused && !state.reduced) {
        const rect=b.button.getBoundingClientRect();
        b.tiltY=clamp((e.clientX-rect.left)/rect.width-.5,-.5,.5)*14;
        b.tiltX=-clamp((e.clientY-rect.top)/rect.height-.5,-.5,.5)*14; requestDraw();
      }
    });
    const release = () => {
      if (!b.drag) return;
      const d=b.drag; b.drag=null; b.suppressClick=d.moved;
      if (performance.now()-d.lastT>100) b.vx=b.vy=0;
      if (b.button.hasPointerCapture(d.id)) b.button.releasePointerCapture(d.id);
      b.button.classList.remove('is-dragging');
      if (state.paused || state.reduced) { b.dx=b.dy=b.vx=b.vy=0; }
      reveal(b);
    };
    b.button.addEventListener('pointerup',release);
    b.button.addEventListener('pointercancel',release);
    b.button.addEventListener('lostpointercapture',release);
  }

  function resize() {
    const reference=layers[state.layer].stage;
    width=reference.clientWidth; height=reference.clientHeight;
    if (!width || !height) return;
    const parentRect=viewport.getBoundingClientRect(), stageRect=reference.getBoundingClientRect();
    const slideOffset=(state.layer-state.progress)*track.clientWidth;
    host.style.left=`${stageRect.left-parentRect.left-slideOffset}px`;
    host.style.top=`${stageRect.top-parentRect.top}px`;
    host.style.width=`${width}px`;host.style.height=`${height}px`;
    for (const layer of layers) {
      const placements=layer.bubbles.length===3 ? [[.25,.24,.205],[.75,.48,.205],[.4,.75,.205]] : [[.3,.31,.265],[.72,.68,.27]];
      layer.bubbles.forEach((b,i)=>{
        const [x,y,r]=placements[i]; b.x=width*x;b.y=height*y;b.r=Math.min(width*r,height*(layer.bubbles.length===3?.19:.265));
        b.button.style.width=`${b.r*2}px`;b.button.style.height=`${b.r*2}px`;
        b.button.style.left=`${b.x-b.r}px`;b.button.style.top=`${b.y-b.r}px`;
      });
    }
    if (renderer) {
      renderer.setSize(width,height,false);camera.left=-width/2;camera.right=width/2;camera.top=height/2;camera.bottom=-height/2;camera.updateProjectionMatrix();
    }
    requestDraw();
  }

  function createWebGL() {
    if (webglAttempted || !window.THREE) return;
    webglAttempted=true;
    const T=window.THREE;
    try {
      renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'});
      renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));
      renderer.outputColorSpace=T.SRGBColorSpace;
      renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.1;
      renderer.domElement.setAttribute('aria-hidden','true');host.appendChild(renderer.domElement);
      scene=new T.Scene();scene.background=new T.Color('#f2f5fa');
      camera=new T.OrthographicCamera(-width/2,width/2,height/2,-height/2,.1,2000);camera.position.z=1000;
      // An original studio environment supplies genuine reflected softboxes to the glass.
      const studio=new T.Scene();studio.background=new T.Color('#b9cce6');
      const panel=(w,h,x,y,z,color,power=1)=>{
        const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(color).multiplyScalar(power),side:T.DoubleSide}));
        m.position.set(x,y,z);m.lookAt(0,0,0);studio.add(m);
      };
      panel(5,8,-4,5,4,'#ffffff',4);panel(2,8,5,1,3,'#ffffff',3);
      panel(9,1.5,0,-5,3,'#b0ddff',2);panel(5,5,1,3,-5,'#6485b4',.75);
      panel(3,.5,-2,1,6,'#ffffff',4);panel(5,6,0,-2,-6,'#eff6ff',2);
      const pmrem=new T.PMREMGenerator(renderer);
      const env=pmrem.fromScene(studio,.035,.1,100);scene.environment=env.texture;pmrem.dispose();
      studio.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.dispose();}});
      scene.add(new T.AmbientLight(0xffffff,2));
      const key=new T.DirectionalLight(0xffffff,3);key.position.set(-400,600,800);scene.add(key);
      glassMaterial=new T.MeshPhysicalMaterial({color:'#ffffff',metalness:0,roughness:.012,transmission:1,thickness:12,ior:1.18,clearcoat:1,clearcoatRoughness:.015,envMapIntensity:2.2,transparent:true,opacity:.36,depthWrite:false});
      shellGeometry=new T.SphereGeometry(1,80,56);
      rimMaterial=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{},vertexShader:`varying vec3 n; varying vec3 v; void main(){vec4 p=modelViewMatrix*vec4(position,1.0);n=normalize(normalMatrix*normal);v=normalize(-p.xyz);gl_Position=projectionMatrix*p;}`,fragmentShader:`
        varying vec3 n; varying vec3 v;
        void main(){
          vec3 N=normalize(n);float f=pow(1.0-abs(dot(N,normalize(v))),2.7);float r=length(N.xy);float a=atan(N.y,N.x);
          float outer=exp(-pow((r-.986)*150.,2.));
          float inner=exp(-pow((r-.93)*67.,2.))*(.4+.6*pow(sin(a*2.+.5),2.));
          float leftArc=exp(-pow((r-.81)*32.,2.))*smoothstep(.12,.6,N.y)*(1.-smoothstep(-.2,.05,N.x));
          float rightArc=exp(-pow((r-.86)*45.,2.))*smoothstep(.25,.7,N.x)*smoothstep(-.15,.3,N.y)*(1.-smoothstep(.75,.92,N.y));
          float glint=pow(max(0.,dot(N,normalize(vec3(-.5,.65,.6)))),85.);
          float light=clamp(N.y*.65-N.x*.3+.5,0.,1.);
          vec3 c=mix(vec3(.28,.59,.97),vec3(.88,.96,1.),light);
          float shine=outer*.55+inner*.8+leftArc*.85+rightArc*.9+glint*.8;
          c=mix(c,vec3(1.),clamp(shine*1.4,0.,1.));
          gl_FragColor=vec4(c,clamp(f*.72+shine,0.,.96));
        }`});
      const shadowCanvas=document.createElement('canvas');shadowCanvas.width=256;shadowCanvas.height=128;
      const ctx=shadowCanvas.getContext('2d');ctx.scale(1,.5);
      const gradient=ctx.createRadialGradient(128,128,0,128,128,128);gradient.addColorStop(0,'rgba(76,118,176,.25)');gradient.addColorStop(.5,'rgba(88,132,189,.10)');gradient.addColorStop(1,'rgba(88,132,189,0)');ctx.fillStyle=gradient;ctx.fillRect(0,0,256,256);
      shadowMaterial=new T.MeshBasicMaterial({map:new T.CanvasTexture(shadowCanvas),transparent:true,depthWrite:false});
      for(const layer of layers) for(const b of layer.bubbles){
        const group=new T.Group();const glass=new T.Mesh(shellGeometry,glassMaterial);const rim=new T.Mesh(shellGeometry,rimMaterial);rim.scale.setScalar(1.003);group.add(glass,rim);scene.add(group);b.mesh=group;
        b.shadow=new T.Mesh(new T.PlaneGeometry(1,1),shadowMaterial);b.shadow.position.z=-250;scene.add(b.shadow);
      }
      renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();webglLost=true;root.classList.remove('has-bubble-webgl');});
      renderer.domElement.addEventListener('webglcontextrestored',()=>{webglLost=false;resize();requestDraw();});
      resize();
    } catch(error) {
      renderer?.dispose();renderer=null;host.replaceChildren();root.classList.remove('has-bubble-webgl');
      console.warn('Glass rendering unavailable; interactive CSS bubbles remain available.',error.message);
    }
  }

  function draw(now) {
    frame=0;if(!visible || document.hidden) {last=0;return;}
    const dt=Math.min(.032,last?(now-last)/1000:.016);last=now;
    const moving=!state.paused&&!state.reduced;
    const active=state.layer;
    const progress=state.reduced?active:state.progress;
    host.style.transform=`translateX(${(active-progress)*track.clientWidth}px)`;
    host.style.opacity=String(Math.max(0,1-Math.abs(active-progress)*2.4));
    for(const layer of layers) for(const b of layer.bubbles){
      if(b.mesh){b.mesh.visible=b.shadow.visible=layer.layer===active;}
      if(layer.layer!==active) continue;
      const held=b.hover||b.focused||b.pinned||!!b.drag;
      if(moving&&!held){
        b.time+=dt;
        b.floatX=Math.sin(b.time*.64+b.index)*width*.018;
        b.floatY=Math.cos(b.time*.79+b.index)*height*.018;
      }
      if(moving&&!b.drag){
        b.vx+=(-100*b.dx-10*b.vx)*dt;b.vy+=(-100*b.dy-10*b.vy)*dt;
        b.dx+=b.vx*dt;b.dy+=b.vy*dt;
        if(Math.abs(b.dx)+Math.abs(b.vx)<.03)b.dx=b.vx=0;
        if(Math.abs(b.dy)+Math.abs(b.vy)<.03)b.dy=b.vy=0;
      }
      const targetScale=moving&&(b.hover||b.pinned||b.drag)?1.055:1;
      if(moving){b.scaleV+=((targetScale-b.scale)*100-b.scaleV*10)*dt;b.scale+=b.scaleV*dt;}else{b.scale=1;b.scaleV=0;}
      const visibleRadius=b.r*b.scale;
      const x=clamp(b.dx+b.floatX,visibleRadius-b.x+3,width-visibleRadius-b.x-3);
      const y=clamp(b.dy+b.floatY,visibleRadius-b.y+5,height-visibleRadius-b.y-12);
      b.button.style.transform=`translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,0) scale(${b.scale.toFixed(4)})`;
      b.face.style.transform=`rotateX(${moving?b.tiltX:0}deg) rotateY(${moving?b.tiltY:0}deg)`;
      if(b.mesh){
        b.mesh.position.set(b.x+x-width/2,height/2-b.y-y,0);b.mesh.scale.setScalar(b.r*b.scale);
        b.shadow.position.x=b.mesh.position.x+4;b.shadow.position.y=b.mesh.position.y-b.r*.97;
        b.shadow.scale.set(b.r*2.6,b.r*.45,1);
      }
    }
    if(renderer&&!webglLost){renderer.render(scene,camera);root.classList.add('has-bubble-webgl');}
    if(moving)requestDraw();
  }
  document.addEventListener('weather-experience-change',e=>{
    const previous=state.layer;state=e.detail;
    if(previous!==state.layer){
      for(const b of layers[previous].bubbles){b.pinned=false;b.hover=false;b.focused=false;b.dismissed=false;b.tiltX=b.tiltY=0;reveal(b);}
      resize();
    }
    requestDraw();
  });
  document.addEventListener('visibilitychange',()=>{last=0;if(!document.hidden)requestDraw();});
  new ResizeObserver(resize).observe(viewport);
  new IntersectionObserver(entries=>{
    visible=entries[0].isIntersecting;last=0;
    if(visible){createWebGL();resize();requestDraw();}
  },{rootMargin:'100px'}).observe(viewport);
  resize();
})();
