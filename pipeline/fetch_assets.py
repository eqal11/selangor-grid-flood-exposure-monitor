"""Download district chunks from Overpass; retain last good cache on failure.

The supplied real-data seed came from Geofabrik because all tested Overpass
mirrors failed. --refresh tries Overpass; --extract obtains the free PBF fallback.
"""
import argparse, json, hashlib
import geopandas as gpd
from shapely.geometry import Point, Polygon, LineString, mapping
from .common import *

def convert(elements):
    features=[]
    for e in elements:
        tags=e.get('tags',{}); geom=None
        if e['type']=='node' and 'lat' in e: geom=Point(e['lon'],e['lat'])
        elif e['type']=='way' and len(e.get('geometry',[]))>=2:
            c=[(x['lon'],x['lat']) for x in e['geometry']]
            geom=Polygon(c) if tags.get('power')=='substation' and len(c)>=4 and c[0]==c[-1] else LineString(c)
        elif e['type']=='relation':
            # Assemble outer rings rather than replace a relation with a guessed centre.
            from shapely.ops import polygonize, unary_union
            parts=[LineString([(n['lon'],n['lat']) for n in m['geometry']]) for m in e.get('members',[]) if m.get('role') in ('outer','') and len(m.get('geometry',[]))>=2]
            polygons=list(polygonize(unary_union(parts))) if parts else []
            if polygons: geom=unary_union(polygons)
        if geom is not None and not geom.is_empty:
            features.append({'type':'Feature','properties':{'osm_id':f"{e['type']}/{e['id']}",**tags},'geometry':mapping(geom)})
    return features

def main(refresh=False, extract=False):
    if extract:
        from .scan_pbf import scan
        url='https://download.geofabrik.de/asia/malaysia-singapore-brunei-latest.osm.pbf'
        pbf=download(url, RAW/'malaysia.osm.pbf')
        scan(pbf, RAW)
        atomic_json(RAW/'osm_source.json',{'source':'Geofabrik cached extract','downloaded_at':now_iso()})
        atomic_json(RAW/'osm_provenance.json',{'url':url,'downloaded_at':now_iso(),'sha256':hashlib.sha256(pbf.read_bytes()).hexdigest()})
        return
    if not refresh and (RAW/'assets_geofabrik.geojson').exists():
        LOG.info('Using verified real OSM seed; --refresh retries Overpass, --extract refreshes Geofabrik'); return
    districts=gpd.read_file(RAW/'adm2.geojson')
    districts['shapeName']=districts['shapeName'].replace({'Ulu Langat':'Hulu Langat','Ulu Selangor':'Hulu Selangor'});districts=districts[districts.shapeName.isin(CONFIG['districts'])]
    all_features=[]; success=True
    for _,d in districts.iterrows():
        cache=RAW/f"overpass_{d.shapeName.replace(' ','_')}.json"
        data=read_json(cache) if not refresh else None
        if data is None:
            w,s,e,n=d.geometry.bounds
            bbox=f'{s-.005},{w-.005},{n+.005},{e+.005}'
            query=f'[out:json][timeout:90];(nwr[power~"^(substation|line|minor_line|tower)$"]({bbox});way[waterway~"^(river|stream|canal)$"]({bbox}););out geom;'
            for endpoint in CONFIG['overpass_endpoints']:
                try:
                    data=request(endpoint,params={'data':query},timeout=(15,110),attempts=1).json()
                    if 'elements' not in data or data.get('remark'): raise ValueError('Incomplete Overpass response')
                    atomic_json(cache,data); break
                except Exception as ex: LOG.warning('Overpass %s %s: %s', d.shapeName, endpoint,ex)
        if data is None: success=False; continue
        all_features += convert(data['elements'])
    if not success:
        if (RAW/'assets_geofabrik.geojson').exists():
            LOG.warning('Partial download rejected; retaining complete Geofabrik seed'); return
        raise RuntimeError('No complete OSM inventory. Run --extract for Geofabrik fallback.')
    # Keep overlapping district chunks in raw; clean_assets deduplicates stable IDs.
    for name,features in [('assets_overpass',[x for x in all_features if x['properties'].get('power')]),('rivers_overpass',[x for x in all_features if not x['properties'].get('power')])]:
        atomic_json(RAW/f'{name}.geojson',{'type':'FeatureCollection','features':features})
    atomic_json(RAW/'osm_source.json',{'source':'Overpass district chunks','downloaded_at':now_iso()})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--refresh',action='store_true');p.add_argument('--extract',action='store_true');a=p.parse_args();main(a.refresh,a.extract)
