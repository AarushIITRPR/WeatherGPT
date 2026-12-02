import React,{useState} from 'react';
import {CloudRain,Sun,CloudSun,ZoomIn,ZoomOut,ArrowRight,RefreshCw} from 'lucide-react';
import maize from './assets/maize-soil.png';
import wheat from './assets/wheat-soil.png';
import cotton from './assets/cotton-soil.png';

const images={maize,wheat,cotton};
const number=n=>Number(n).toLocaleString('en-IN',{maximumFractionDigits:1});
export const hour=t=>new Date(t).toLocaleTimeString('en-IN',{hour:'numeric',minute:'2-digit',timeZone:'Asia/Kolkata'});
export function forecastSummary(weather){
 if(!weather)return 'Weather is unavailable';
 const wet=weather.hourly.slice(0,24).find(r=>r.rain_mm>=.1);
 return wet?`Rain forecast around ${hour(wet.time)}`:'Little or no rain in the next 24 hours';
}
export function SoilScene({crop='Maize',top=19,deep=23,compact=false,showControls=true}){
 const [zoom,setZoom]=useState(false),[layer,setLayer]=useState(null);
 const source=images[crop.toLowerCase()];
 if(!source)return <div className="unknown-crop"><span>{crop}</span><p>Soil readings are available. No crop illustration is provided.</p></div>;
 return <figure className={`soil-scene ${compact?'compact':''} ${zoom?'zoomed':''}`}>
  <div className="soil-window"><div className="soil-art">
   <img src={source} alt={`${crop} roots shown in a soil cutaway`} draggable="false"/>
   <div className="moisture-wash upper" style={{opacity:Math.min(.48,top/100),transform:`scaleY(${.35+top/90})`}}/>
   <div className="moisture-wash lower" style={{opacity:Math.min(.52,deep/100),transform:`scaleY(${.35+deep/90})`}}/>
   {showControls&&<><button className={`soil-probe top ${layer==='top'?'selected':''}`} aria-label={`Inspect upper soil: ${number(top)} percent`} aria-pressed={layer==='top'} onClick={()=>setLayer(layer==='top'?null:'top')}><span/><span className="probe-label">{number(top)}%</span></button><button className={`soil-probe deep ${layer==='deep'?'selected':''}`} aria-label={`Inspect deeper soil: ${number(deep)} percent`} aria-pressed={layer==='deep'} onClick={()=>setLayer(layer==='deep'?null:'deep')}><span/><span className="probe-label">{number(deep)}%</span></button></>}
  </div></div>
  {showControls&&<figcaption><span aria-live="polite">{layer?`${layer==='top'?'Near the surface':'Deeper in the soil'} · ${number(layer==='top'?top:deep)}%`:'Illustration responds to demo readings'}</span><button className="text-link" onClick={()=>setZoom(!zoom)} aria-pressed={zoom}>{zoom?<ZoomOut size={17}/>:<ZoomIn size={17}/>} {zoom?'Whole plant':'Inspect roots'}</button></figcaption>}
 </figure>;
}
export function WeatherStrip({weather,busy,onOpen,onRefresh}){
 const rainy=weather?.hourly.slice(0,24).some(r=>r.rain_mm>=.1),Icon=rainy?CloudRain:CloudSun;
 return <div className="weather-strip"><Icon className={rainy?'rain-icon':''} size={43} strokeWidth={1.3}/><div><strong>{busy?'Getting your local forecast…':forecastSummary(weather)}</strong><span>{weather?`Open-Meteo · Updated ${hour(weather.retrieved_at)}`:'A live forecast is needed to check irrigation.'}</span></div>{weather?<button className="text-link" onClick={onOpen}>Hourly weather <ArrowRight size={17}/></button>:<button className="text-link" disabled={busy} onClick={onRefresh}><RefreshCw size={17}/>Retry</button>}</div>;
}
export function WeatherChart({weather}){
 const [metric,setMetric]=useState('rain_mm'),[selected,setSelected]=useState(0);
 if(!weather)return null;
 const rows=weather.hourly.slice(0,24),r=rows[selected]||rows[0],rain=metric==='rain_mm';
 const max=Math.max(rain?2:10,...rows.map(x=>x[metric])),min=rain?0:Math.min(0,...rows.map(x=>x[metric]));
 const height=v=>Math.max(0,(v-min)/(max-min)*100);
 return <section className="weather-chart" aria-label="Hourly forecast">
  <div className="chart-toolbar"><div className="segmented" aria-label="Weather measurement">{[['rain_mm','Rainfall'],['temp_c','Temperature'],['wind_kph','Wind']].map(([key,label])=><button key={key} aria-pressed={metric===key} onClick={()=>setMetric(key)}>{label}</button>)}</div><div className="hour-reading" aria-live="polite"><span>{hour(r.time)}</span><strong>{number(r[metric])} <small>{rain?'mm':metric==='temp_c'?'°C':'km/h'}</small></strong></div></div>
  <div className="chart-area"><div className="chart-axis">{[1,.75,.5,.25,0].map(t=><span key={t}>{number(min+(max-min)*t)}</span>)}</div><div className="hour-columns">{rows.map((x,i)=><button className={`hour-column ${selected===i?'active':''}`} key={x.time} onMouseEnter={()=>setSelected(i)} onFocus={()=>setSelected(i)} onClick={()=>setSelected(i)} aria-label={`${hour(x.time)}: ${number(x[metric])} ${rain?'millimetres':metric==='temp_c'?'degrees Celsius':'kilometres per hour'}`} aria-pressed={selected===i}><span className="weather-bar" style={{height:`${height(x[metric])}%`}}/><span className="zero-dot" style={{opacity:x[metric]===0?1:0}}/><span className="hour-label">{i%4===0?hour(x.time):''}</span></button>)}</div></div>
  <div className="chart-bottom"><span>{rain?'Rainfall amount · mm':metric==='temp_c'?'Temperature · °C':'Wind speed · km/h'}</span><span>India time · next 24 hours</span></div>
  <input className="forecast-scrubber" aria-label="Forecast hour" type="range" min="0" max={rows.length-1} value={selected} onChange={e=>setSelected(+e.target.value)}/>
  <p className="chart-explanation">{rain?`Rain chance at ${hour(r.time)}: ${number(r.probability_pct)}%. Amount and probability are different measurements.`:'Move across the chart to explore the forecast.'}</p>
 </section>;
}
