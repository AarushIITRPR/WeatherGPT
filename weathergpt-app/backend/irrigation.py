"""Transparent educational root-zone bucket model, not a calibrated agronomic prescription."""
from datetime import datetime, timezone
from .models import Farm, Sensors

def calculate(farm: Farm, sensors: Sensors, weather: dict):
    # Two representative probes cover equal halves of the configured root zone.
    theta=(sensors.moisture_top_pct+sensors.moisture_deep_pct)/200
    fc=farm.field_capacity/100; wp=farm.wilting_point/100; z=farm.root_depth_m
    taw=1000*(fc-wp)*z
    raw=taw*farm.depletion_fraction
    depletion=max(0,min(taw,1000*(fc-theta)*z))
    rain=sum(x['rain_mm'] for x in weather['hourly'][:24])
    eto=sum(x['et0_mm'] for x in weather['hourly'][:24])
    etc=eto*farm.crop_coefficient
    # Effective fraction is a declared scenario assumption, not probability * amount.
    effective_rain=min(depletion+etc,rain*0.8)
    projected=max(0,min(taw,depletion+etc-effective_rain))
    target=taw*0.2
    current_need=depletion>=raw
    later_need=projected>=raw
    status='irrigate' if current_need else 'review' if later_need else 'wait'
    # Never defer a current threshold crossing solely on predicted rain.
    basis=depletion if current_need else projected
    net=max(0,basis-target) if (current_need or later_need) else 0
    gross=net/(farm.efficiency_pct/100)
    liters=gross*farm.area_ha*10000
    minutes=liters/farm.flow_lpm
    age=(datetime.now(timezone.utc)-sensors.observed_at.astimezone(timezone.utc)).total_seconds()/3600
    warnings=[]
    if age>24:
        status='needs_data'; warnings.append('Sensor readings are older than 24 hours. Refresh them before scheduling.')
    if farm.crop.lower() not in ('wheat','maize','cotton'):
        status='needs_data';warnings.append('This simplified calculator supports wheat, maize and cotton scenarios only.')
    if theta<wp: warnings.append('Moisture is below the assumed wilting point. Check the simulated readings and parameters.')
    if theta>fc: warnings.append('Moisture is above field capacity. Additional drainage is not represented in this estimate.')
    if status=='needs_data':net=gross=liters=minutes=0
    timing={'irrigate':'Current soil deficit crosses the configured threshold. Inspect before irrigating.',
            'review':'Threshold may be crossed within 24 hours. Recheck moisture before applying water.',
            'wait':'No irrigation indicated within 24 hours under these assumptions.',
            'needs_data':'Update the missing or unsuitable inputs before calculating an amount.'}[status]
    series=[]
    deficit=depletion
    for i,row in enumerate(weather['hourly'][:24]):
        deficit=max(0,min(taw,deficit+row['et0_mm']*farm.crop_coefficient-row['rain_mm']*0.8))
        series.append({'time':row['time'],'moisture_pct':round(100*(fc-deficit/(1000*z)),2),'deficit_mm':round(deficit,2)})
    return {'status':status,'timing':timing,'root_moisture_pct':round(theta*100,2),'depletion_mm':round(depletion,2),
        'available_water_mm':round(taw,2),'trigger_mm':round(raw,2),'target_depletion_mm':round(target,2),
        'projected_depletion_mm':round(projected,2),'net_mm':round(net,2),'gross_mm':round(gross,2),
        'litres':round(liters),'pump_minutes':round(minutes),'rain_24h_mm':round(rain,2),'et0_24h_mm':round(eto,2),
        'crop_et_24h_mm':round(etc,2),'effective_rain_mm':round(effective_rain,2),'series':series,'warnings':warnings,
        'basis':'Hypothetical sensor readings and user-supplied parameters; not field validated.',
        'assumptions':['Two moisture probes represent equal halves of the configured root zone.',
            'Effective forecast rainfall is assumed to be 80% of forecast amount, limited by storage deficit.',
            'Refill target is 20% depletion of total available water, not full field capacity.',
            'No capillary rise, salinity model or spatial variability; crop coefficient is supplied by the user.',
            'Pump duration assumes constant measured flow and the supplied application efficiency.'],
        'formulae':['TAW = (field capacity − wilting point) × root depth × 1000',
                    'Depletion = (field capacity − root-zone VWC) × root depth × 1000',
                    'Gross depth = net depth / irrigation efficiency',
                    'Volume (L) = gross depth (mm) × area (ha) × 10,000']}

