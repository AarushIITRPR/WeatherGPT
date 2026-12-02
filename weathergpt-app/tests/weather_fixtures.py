"""Synthetic weather fixtures for offline tests only; never served by the application."""
import math
from datetime import datetime,timedelta
from backend.models import now
from backend.weather import IST

def scenario(mode):
    start=datetime.now(IST).replace(minute=0,second=0,microsecond=0)
    hourly=[]
    for i in range(48):
        t=start+timedelta(hours=i)
        sun=max(0,math.sin((t.hour-6)/12*math.pi))
        rain=2.5 if mode=='rain' and i in (10,11,12,13,14,15) else 0
        hourly.append({'time':t.isoformat(),'temp_c':round(22+sun*(17 if mode=='heat' else 9),1),
            'rain_mm':rain,'probability_pct':85 if rain else 8,'humidity_pct':80 if rain else 58,
            'wind_kph':14 if rain else 7,'et0_mm':round(sun*(0.85 if mode=='heat' else 0.52),3)})
    return {'source':'Simulated forecast','mode':mode,'retrieved_at':now(),'timezone':'Asia/Kolkata',
            'hourly':hourly,'cached':False,'attribution':'Synthetic teaching scenario; not live weather.'}

