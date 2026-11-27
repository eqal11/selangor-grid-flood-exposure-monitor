"""Validate deliverables against one another using the actual exported data."""
import csv,json,zipfile
import geopandas as gpd
from .common import *

def main():
    for name in ['index.html','story.html','about.html','common.js','app.js','story.js','style.css']:
        assert (ROOT/'web'/name).stat().st_size>100, f'Empty or missing web source: {name}'
    gpkg=PROCESSED/'selangor_grid.gpkg'
    expected={'substations','stations','districts','lines','susceptibility','state','footprints','towers','rivers'}
    assert expected.issubset(set(gpd.list_layers(gpkg).name))
    subs=gpd.read_file(gpkg,layer='substations');districts=gpd.read_file(gpkg,layer='districts')
    assert subs.crs.to_epsg()==3168 and subs.geometry.is_valid.all()
    assert subs.osm_id.is_unique and len(subs)>0 and len(districts)==9
    assert ((subs.exposure_score>=0)&(subs.exposure_score<=100)|subs.exposure_score.isna()).all()
    assert subs.loc[subs.exposure_score.isna(),'exposure_class'].eq('Unverified').all()
    assert len(subs)==sum(r['substations'] for r in read_json(PROCESSED/'district_stats.json'))
    web=read_json(WEB/'substations.geojson');assert len(web['features'])==len(subs)
    assert len(gpd.read_file(PROCESSED/'substations_shapefile/substations.shp'))==len(subs)
    for p in WEB.glob('*.json'):json.loads(p.read_text(encoding='utf-8'))
    for p in WEB.glob('*.geojson'):json.loads(p.read_text(encoding='utf-8'))
    assert sum(p.stat().st_size for p in WEB.glob('*') if p.is_file())<25_000_000
    history=list(csv.DictReader((PROCESSED/'levels_history.csv').open(encoding='utf-8')))
    assert len({(r['internal_id'],r['observed_at']) for r in history})==len(history)
    qgz=ROOT/'qgis/selangor_grid.qgz'
    assert qgz.exists() and any(n.endswith('.qgs') for n in zipfile.ZipFile(qgz).namelist())
    result={'validated_at':now_iso(),'substations':len(subs),'districts':len(districts),'layers':len(gpd.list_layers(gpkg)),'history_rows':len(history),'web_mb':round(sum(p.stat().st_size for p in WEB.glob('*') if p.is_file())/1e6,3),'result':'passed'}
    atomic_json(ROOT/'docs/validation.json',result);LOG.info('Validation %s',result)
    return result
if __name__=='__main__':main()
