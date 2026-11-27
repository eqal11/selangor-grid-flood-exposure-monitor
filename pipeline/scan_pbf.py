"""Geofabrik PBF fallback. Preserves OSM identities and original geometries."""
import json
from pathlib import Path
from collections import Counter
import osmium, shapely.wkb
from shapely import make_valid, prepare
from shapely.geometry import shape, mapping, Point, Polygon, LineString
from .common import RAW, LOG, atomic_json

def scan(pbf, output=RAW):
    state=make_valid(shape(next(f['geometry'] for f in json.loads((output/'adm1.geojson').read_text())['features'] if f['properties']['shapeName']=='Selangor')))
    prepare(state); assets=[]; rivers=[]; errors=[]
    class Scan(osmium.SimpleHandler):
        def node(self,n):
            if n.tags.get('power') not in ['substation','tower']: return
            g=Point(n.location.lon,n.location.lat)
            if state.covers(g): self.add('node',n,g)
        def way(self,w):
            power=w.tags.get('power');water=w.tags.get('waterway')
            if power not in ['substation','line','minor_line','tower'] and water not in ['river','stream','canal']: return
            try:
                c=[(n.lon,n.lat) for n in w.nodes]
                g=Polygon(c) if power=='substation' and w.is_closed() and len(c)>=4 else LineString(c)
                if state.intersects(g) and (power!='substation' or state.covers(g.representative_point())): self.add('way',w,g)
            except Exception as e: errors.append(str(e))
        def area(self,a):
            if a.from_way() or a.tags.get('power')!='substation': return
            try:
                g=shapely.wkb.loads(osmium.geom.WKBFactory().create_multipolygon(a),hex=True)
                if state.covers(g.representative_point()): self.add('relation',a,g,a.orig_id())
            except Exception as e: errors.append(str(e))
        def add(self,t,obj,g,oid=None):
            tags=dict(obj.tags)
            f={'type':'Feature','properties':{'osm_id':f'{t}/{oid or obj.id}',**tags},'geometry':mapping(g)}
            (assets if tags.get('power') else rivers).append(f)
    Scan().apply_file(str(pbf),locations=True,idx='flex_mem')
    for name,fs in [('assets_geofabrik',assets),('rivers_geofabrik',rivers)]:atomic_json(output/f'{name}.geojson',{'type':'FeatureCollection','features':fs})
    LOG.info('PBF count %s; rivers=%s; errors=%s',Counter(f['properties']['power'] for f in assets),len(rivers),len(errors))
