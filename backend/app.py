import json
from pathlib import Path
import geopandas as gpd
from shapely.geometry import Point
from fastapi import FastAPI, Query, HTTPException

ROOT=Path(__file__).resolve().parents[1];GPKG=ROOT/'data/processed/selangor_grid.gpkg'
app=FastAPI(title='Selangor Grid Flood Exposure Monitor',version='1.0.0',description='OSM proxy inventory and public JPS screening; not an official warning service.')

def layer(name):
    if not GPKG.exists():raise HTTPException(503,'Run the pipeline first')
    return gpd.read_file(GPKG,layer=name)

def features(g):return json.loads(g.to_crs(4326).to_json(drop_id=True,na='null'))

@app.get('/assets')
def assets(kind:str=Query('substations',pattern='^(substations|lines|towers)$'),district:str|None=None,exposure:str|None=None,limit:int=Query(1000,ge=1,le=10000)):
    g=layer(kind)
    if district:g=g[g.district.str.casefold()==district.casefold()]
    if exposure and 'exposure_class' in g:g=g[g.exposure_class.str.casefold()==exposure.casefold()]
    return features(g.head(limit))

@app.get('/stats/district')
def stats():
    g=layer('districts').drop(columns='geometry');rows=json.loads(g.to_json(orient='records'))
    subs=layer('substations');unassigned=subs[subs.district=='Unassigned']
    if len(unassigned):
        rows.append({'district':'Unassigned','substations':len(unassigned),'high':int((unassigned.exposure_class=='High').sum()),'medium':int((unassigned.exposure_class=='Medium').sum()),'low':int((unassigned.exposure_class=='Low').sum()),'unverified':int((unassigned.exposure_class=='Unverified').sum()),'population_2025':None})
    return rows

@app.get('/priority')
def priority(limit:int=Query(20,ge=1,le=1000)):
    g=layer('substations').sort_values('rank').head(limit);return features(g)

@app.get('/nearby')
def nearby(lat:float=Query(...,ge=-90,le=90),lon:float=Query(...,ge=-180,le=180),radius_km:float=Query(5,gt=0,le=50)):
    g=layer('substations');p=gpd.GeoSeries([Point(lon,lat)],crs=4326).to_crs(g.crs).iloc[0]
    g['distance_km']=g.distance(p)/1000;return features(g[g.distance_km<=radius_km].sort_values('distance_km'))
