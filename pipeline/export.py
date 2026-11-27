import csv, json, shutil
from datetime import datetime, timezone, timedelta
import geopandas as gpd
import pandas as pd
import numpy as np
from PIL import Image
import rasterio
from rasterio.warp import calculate_default_transform,reproject,Resampling
from .common import *

def geojson(gdf, path, tolerance=0):
    g=gdf.copy()
    if tolerance:g.geometry=g.geometry.simplify(tolerance,preserve_topology=True)
    g=g.to_crs('EPSG:4326')
    # GeoPandas serializes NaN as JSON null. Coordinate precision reduces web payload.
    obj=json.loads(g.to_json(drop_id=True,na='null'))
    def precision(v):
        if isinstance(v,list):return [precision(x) for x in v]
        if isinstance(v,float):return round(v,6)
        return v
    for f in obj['features']:f['geometry']['coordinates']=precision(f['geometry']['coordinates'])
    atomic_json(path,obj)

def export_overlay():
    with rasterio.open(PROCESSED/'susceptibility.tif') as src:
        tr,w,h=calculate_default_transform(src.crs,'EPSG:4326',src.width,src.height,*src.bounds)
        target=np.full((h,w),-9999,dtype='float32')
        reproject(rasterio.band(src,1),target,src_transform=src.transform,src_crs=src.crs,dst_transform=tr,dst_crs='EPSG:4326',dst_nodata=-9999,resampling=Resampling.nearest)
        rgba=np.zeros((h,w,4),dtype=np.uint8);valid=target!=-9999
        rgba[valid & (target<35)]=[68,137,126,90];rgba[valid & (target>=35) & (target<65)]=[216,174,73,130];rgba[valid & (target>=65)]=[196,86,62,160]
        Image.fromarray(rgba).save(WEB/'susceptibility.png',optimize=True)
        from rasterio.transform import array_bounds
        west,south,east,north=array_bounds(h,w,tr)
        atomic_json(WEB/'overlay.json',{'bounds':[[south,west],[north,east]],'resolution_m':CONFIG['raster_resolution_m']})

def archive_context():
    rows=list(csv.reader((RAW/'flood_history_2000_2010.csv').open(encoding='utf-8',errors='replace',newline='')))
    state=None;out=[]
    for r in rows:
        if len(r)<15:continue
        if r[-1].strip():state=r[-1].strip()
        if (state or '').lower()!='selangor' or 'No. of Flood Event' not in r[1]:continue
        def number(x):
            try:return int(x)
            except (TypeError,ValueError):return None
        annual={str(y):number(r[i+2]) for i,y in enumerate(range(2000,2011))}
        out.append({'basin':' '.join(r[0].split()),'annual_events':annual,'reported_total':number(r[13]),'summed_annual':sum(x for x in annual.values() if x is not None)})
    atomic_json(WEB/'historical_context.json',{'period':'2000–2010','source':'JPS / archive.data.gov.my','records':out,'note':'Reported totals and annual sums can differ. Blanks remain null. Context only; not used to train or validate susceptibility.'})

def main():
    # Build a complete replacement, never mutate the delivered GeoPackage in place.
    temp=PROCESSED/'selangor_grid.next.gpkg';temp.unlink(missing_ok=True)
    groups=[('analysis.gpkg',['substations','stations','districts']),('static.gpkg',['lines','susceptibility']),('clean.gpkg',['state','footprints','towers','rivers'])]
    for file,layers in groups:
        for layer in layers:
            g=gpd.read_file(PROCESSED/file,layer=layer)
            g.to_file(temp,layer=layer,driver='GPKG')
            if layer in ['substations','stations','districts','lines','rivers','towers']:
                keep=[c for c in g.columns if c not in ['voltage_raw']]
                geojson(g[keep],WEB/f'{layer}.geojson',20 if layer in ['lines','rivers'] else 40 if layer=='districts' else 0)
    temp.replace(PROCESSED/'selangor_grid.gpkg')
    subs=gpd.read_file(PROCESSED/'selangor_grid.gpkg',layer='substations')
    shp=PROCESSED/'substations_shapefile';shp.mkdir(exist_ok=True)
    short=subs[['osm_id','name','district','voltage_kv','exposure_score','exposure_class','geometry']].rename(columns={'voltage_kv':'volt_kv','exposure_score':'exp_score','exposure_class':'exp_class'})
    short.to_crs('EPSG:4326').to_file(shp/'substations.shp',driver='ESRI Shapefile',encoding='UTF-8')
    shutil.make_archive(str(PROCESSED/'substations_shapefile'),'zip',shp)
    shutil.copy2(PROCESSED/'priority.csv',WEB/'priority.csv')
    priority=pd.read_csv(PROCESSED/'priority.csv').head(100)
    atomic_json(WEB/'priority.json',json.loads(priority.to_json(orient='records')))
    for file in ['district_stats.json','source_status.json','analysis_metadata.json','static_metadata.json','quality.json']:
        shutil.copy2(PROCESSED/file,WEB/file)
    weather=read_json(PROCESSED/'weather.json',{'warnings':read_json(RAW/'weather_seed.json',[]),'fetched_at':None,'error':'Weather has not yet refreshed'})
    atomic_json(WEB/'weather.json',weather)
    history=list(csv.DictReader((PROCESSED/'levels_history.csv').open(encoding='utf-8')))
    for x in history:
        for k in ['level_m','alert_m','warning_m','danger_m']:
            try:x[k]=float(x[k]) if x[k] else None
            except ValueError:x[k]=None
    cutoff=datetime.now(timezone.utc)-timedelta(hours=48)
    history=[{k:x[k] for k in ['internal_id','observed_at','level_m','alert_m','warning_m','danger_m']} for x in history if x['observed_at'] and datetime.fromisoformat(x['observed_at'])>=cutoff]
    atomic_json(WEB/'history.json',history)
    atomic_json(WEB/'app_config.json',{k:CONFIG[k] for k in ['station_radius_km','max_observation_age_minutes','static_weights','exposure_static_weight','exposure_live_weight']})
    export_overlay();archive_context()
    bytes_total=sum(f.stat().st_size for f in WEB.glob('*') if f.is_file())
    if bytes_total>25_000_000:raise RuntimeError(f'Web data budget exceeded: {bytes_total}')
    manifest={'exported_at':now_iso(),'web_bytes':bytes_total,'files':{f.name:f.stat().st_size for f in WEB.glob('*') if f.is_file()},'analysis':read_json(PROCESSED/'analysis_metadata.json'),'source':read_json(PROCESSED/'source_status.json')}
    atomic_json(WEB/'manifest.json',manifest);LOG.info('Web export %.2f MB',bytes_total/1e6)

if __name__=='__main__':main()
