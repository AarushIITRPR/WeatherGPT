import math
from datetime import datetime,timedelta,timezone
import httpx
from .models import now

IST=timezone(timedelta(hours=5,minutes=30))
CACHE={}
FIELDS={'temperature_2m':('temp_c','°C'), 'precipitation':('rain_mm','mm'),
        'precipitation_probability':('probability_pct','%'), 'relative_humidity_2m':('humidity_pct','%'),
        'wind_speed_10m':('wind_kph','km/h'), 'et0_fao_evapotranspiration':('et0_mm','mm')}

def normalize(payload):
    hourly=payload.get('hourly',{});units=payload.get('hourly_units',{})
    times=hourly.get('time',[])
    if len(times)!=48 or payload.get('utc_offset_seconds')!=19800:raise ValueError('Unexpected forecast horizon or timezone.')
    for field,(_,unit) in FIELDS.items():
        if units.get(field)!=unit or len(hourly.get(field,[]))!=len(times):raise ValueError('Weather fields or units do not match the request.')
    rows=[];previous=None
    for i,t in enumerate(times):
        stamp=datetime.fromisoformat(t).replace(tzinfo=IST)
        if previous and stamp-previous!=timedelta(hours=1):raise ValueError('Forecast timestamps are not consecutive.')
        previous=stamp; row={'time':stamp.isoformat()}
        for field,(name,_) in FIELDS.items():
            v=hourly[field][i]
            if isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v):raise ValueError(f'Missing or invalid {field}; calculation requires complete data.')
            if name in ('rain_mm','wind_kph','et0_mm') and v<0:raise ValueError('Negative forecast amount.')
            if name in ('probability_pct','humidity_pct') and not 0<=v<=100:raise ValueError('Invalid percentage.')
            row[name]=v
        rows.append(row)
    return rows

async def fetch_weather(farm,mode='live',refresh=False):
    if mode!='live':raise ValueError('Only live weather is supported.')
    key=(farm.latitude,farm.longitude)
    if not refresh and key in CACHE:
        stamp,value=CACHE[key]
        if (datetime.now(timezone.utc)-stamp).total_seconds()<900:return {**value,'cached':True}
    async with httpx.AsyncClient(timeout=25) as client:
        r=await client.get('https://api.open-meteo.com/v1/forecast',params={'latitude':farm.latitude,
            'longitude':farm.longitude,'hourly':','.join(FIELDS),'forecast_hours':48,
            'timezone':'Asia/Kolkata','temperature_unit':'celsius','wind_speed_unit':'kmh','precipitation_unit':'mm'})
        r.raise_for_status();payload=r.json()
    value={'source':'Open-Meteo','mode':'live','retrieved_at':now(),'timezone':'Asia/Kolkata',
           'grid':{'latitude':payload.get('latitude'),'longitude':payload.get('longitude')},
           'hourly':normalize(payload),'cached':False,'attribution':'Open-Meteo · CC BY 4.0',
           'source_url':'https://open-meteo.com/','interval_note':'Precipitation and ET₀ describe the hour ending at the timestamp.'}
    CACHE[key]=(datetime.now(timezone.utc),value)
    return value
