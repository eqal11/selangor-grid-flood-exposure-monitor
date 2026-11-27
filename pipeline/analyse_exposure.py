import argparse, math
from datetime import datetime, timezone
import geopandas as gpd
import pandas as pd
import numpy as np
from shapely.geometry import Point
from .common import *

LIVE={'normal':0,'alert':35,'warning':70,'danger':100}

def exposure_score(static_score,status):
    if static_score is None or not math.isfinite(float(static_score)) or status not in LIVE:return None
    return round(CONFIG['exposure_static_weight']*float(static_score)+CONFIG['exposure_live_weight']*LIVE[status],2)

def is_fresh(station,now=None):
    now=now or datetime.now(timezone.utc)
    try:
        age=(now-datetime.fromisoformat(station['observed_at'])).total_seconds()/60
        return station['online'] and station['observed_status'] in LIVE and -5<=age<=CONFIG['max_observation_age_minutes']
    except (TypeError,ValueError,KeyError):return False

def main(radius=None):
    radius=radius if radius is not None else CONFIG['station_radius_km']
    if radius<=0:raise ValueError('Radius must be positive')
    now=datetime.now(timezone.utc);stations=read_json(PROCESSED/'stations.json',[])
    for x in stations:
        x['fresh']=is_fresh(x,now);x['status']=x['observed_status'] if x['fresh'] else 'unknown'
        if x.get('observed_at'):x['age_minutes']=round((now-datetime.fromisoformat(x['observed_at'])).total_seconds()/60,1)
    atomic_json(PROCESSED/'stations.json',stations)
    located=[x for x in stations if x['located']]
    station_gdf=gpd.GeoDataFrame(located,geometry=[Point(x['longitude'],x['latitude']) for x in located],crs='EPSG:4326').to_crs(CONFIG['analysis_crs'])
    subs=gpd.read_file(PROCESSED/'static.gpkg',layer='substations')
    rows=[]
    for _,a in subs.iterrows():
        distances=station_gdf.distance(a.geometry)/1000
        nearby=station_gdf[distances<=radius]
        fresh=nearby[nearby['fresh']]
        worst=max(fresh.observed_status,key=lambda x:LIVE[x]) if len(fresh) else 'unknown'
        value=exposure_score(a.static_score,worst)
        worst_rows=fresh[fresh.observed_status==worst]
        worst_station=worst_rows.loc[distances.loc[worst_rows.index].idxmin()] if len(worst_rows) else None
        rows.append({'nearby_station_count':len(nearby),'fresh_station_count':len(fresh),'live_status':worst,'exposure_score':value,
            'exposure_class':classification(value) if value is not None else 'Unverified',
            'nearby_station_ids':';'.join(str(x) for x in nearby.internal_id),'station_ids':';'.join(str(x) for x in fresh.internal_id),
            'worst_station':worst_station['name'] if worst_station is not None else None,
            'station_distance_km':round(float(distances.loc[worst_station.name]),3) if worst_station is not None else None,
            'coverage':'live + terrain' if value is not None else 'terrain only; no fresh nearby station'})
    for col in rows[0] if rows else []:subs[col]=[x[col] for x in rows]
    subs['score_as_of']=now.isoformat();subs['radius_km']=radius
    priority=subs.copy();priority['_sort']=priority.exposure_score.fillna(-1)
    priority=priority.sort_values(['_sort','static_score','osm_id'],ascending=[False,False,True]).drop(columns='_sort');priority['rank']=range(1,len(priority)+1)
    subs['rank']=subs.osm_id.map(priority.set_index('osm_id')['rank'])
    districts=gpd.read_file(PROCESSED/'static.gpkg',layer='districts');stats=[]
    names=sorted(set(districts.district)|set(subs.district))
    for name in names:
        s=subs[subs.district==name];d=districts[districts.district==name]
        stats.append({'district':name,'substations':len(s),'high':int((s.exposure_class=='High').sum()),'medium':int((s.exposure_class=='Medium').sum()),'low':int((s.exposure_class=='Low').sum()),'unverified':int((s.exposure_class=='Unverified').sum()),'static_high':int((s.static_class=='High').sum()),'mean_exposure':round(float(s.exposure_score.mean()),2) if s.exposure_score.notna().any() else None,'population_2025':int(d.population_2025.iloc[0]) if len(d) else None})
    for col in ['substations','high','medium','low','unverified','static_high','mean_exposure']:
        districts[col]=districts.district.map({x['district']:x[col] for x in stats})
    gpkg=PROCESSED/'analysis.gpkg';gpkg.unlink(missing_ok=True)
    for name,g in [('substations',subs),('stations',station_gdf),('districts',districts)]:g.to_file(gpkg,layer=name,driver='GPKG')
    atomic_json(PROCESSED/'district_stats.json',stats)
    priority.drop(columns='geometry').to_csv(PROCESSED/'priority.csv',index=False)
    atomic_json(PROCESSED/'analysis_metadata.json',{'generated_at':now.isoformat(),'radius_km':radius,'substations':len(subs),'verified':int(subs.exposure_score.notna().sum()),'high':int((subs.exposure_class=='High').sum()),'unverified':int(subs.exposure_score.isna().sum()),'fresh_stations':int(station_gdf.fresh.sum()),'stations':len(station_gdf)})
    LOG.info('Exposure: %s',read_json(PROCESSED/'analysis_metadata.json'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--radius-km',type=float);main(p.parse_args().radius_km)
