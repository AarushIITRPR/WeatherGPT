from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator

def now():
    return datetime.now(timezone.utc).isoformat()

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

class Farm(Strict):
    name: str = Field(default='Ludhiana demonstration farm', min_length=1, max_length=100)
    district: str = Field(default='Ludhiana, Punjab', min_length=1, max_length=100)
    latitude: float = Field(default=30.901, ge=-90, le=90)
    longitude: float = Field(default=75.8573, ge=-180, le=180)
    crop: str = Field(default='Wheat', min_length=1, max_length=60)
    stage: str = Field(default='Vegetative / tillering', min_length=1, max_length=80)
    soil: Literal['Loam','Sandy loam','Clay loam'] = 'Loam'
    area_ha: float = Field(default=0.4, gt=0, le=1000)
    method: Literal['Drip','Sprinkler','Surface'] = 'Drip'
    field_capacity: float = Field(default=30, ge=5, le=55)
    wilting_point: float = Field(default=14, ge=1, le=40)
    root_depth_m: float = Field(default=0.4, ge=0.1, le=1.5)
    crop_coefficient: float = Field(default=0.9, ge=0.1, le=1.5)
    depletion_fraction: float = Field(default=0.5, ge=0.1, le=0.8)
    efficiency_pct: float = Field(default=85, ge=20, le=100)
    flow_lpm: float = Field(default=200, gt=0, le=100000)
    parameter_note: str = Field(default='User-editable demonstration assumptions; not locally calibrated.', max_length=500)

    @model_validator(mode='after')
    def soil_bounds(self):
        if self.wilting_point >= self.field_capacity:
            raise ValueError('Wilting point must be below field capacity.')
        return self

class Sensors(Strict):
    moisture_top_pct: float = Field(default=19, ge=1, le=60)
    moisture_deep_pct: float = Field(default=23, ge=1, le=60)
    observed_at: datetime = Field(default_factory=lambda:datetime.now(timezone.utc))
    simulated: Literal[True] = True

    @model_validator(mode='after')
    def timestamp(self):
        if self.observed_at.tzinfo is None:
            raise ValueError('Sensor timestamp needs a timezone.')
        if (self.observed_at-datetime.now(timezone.utc)).total_seconds() > 300:
            raise ValueError('Sensor readings cannot be dated in the future.')
        return self

class AnalyseRequest(Strict):
    farm_id: str
    sensors: Sensors
    question: str = Field(default='Should I irrigate my wheat? How much water and when?', min_length=3, max_length=3000)
    weather_mode: Literal['live'] = 'live'
    language: Literal['en','hi'] = 'en'
    use_agent: bool = True
    conversation_id: str | None = None

class SourceRequest(Strict):
    url: str = Field(min_length=10, max_length=2000)

class ActivityRequest(Strict):
    analysis_id: str
    scheduled_for: datetime
    note: str = Field(default='',max_length=500)

class ActivityUpdate(Strict):
    status: Literal['planned','completed','cancelled']

class KeyRequest(Strict):
    api_key: str = Field(min_length=10,max_length=300)
    provider: Literal['nvidia','groq','gemini'] = 'groq'
    model: str = Field(default='openai/gpt-oss-120b',pattern=r'^[a-zA-Z0-9._/-]+$')

