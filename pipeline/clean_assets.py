import re
import numpy as np
import geopandas as gpd
from shapely import make_valid, normalize
from shapely.ops import unary_union
from .common import *

def standardize_voltage(value):
    """OSM voltage is volts. Preserve multiple voltages; never infer missing tags."""
    if value is None or str(value).strip().lower() in ('','nan','none'): return None, None, True
    text=str(value).strip(); values=[]
    for item in text.split(';'):
        match=re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*(kV|V)?\s*',item,re.I)
        if not match: return text,None,True
        v=float(match[1])*(1000 if (match[2] or '').lower()=='kv' else 1)
        if v<=0: return text,None,True
        values.append(v)
    return ';'.join(f'{x:g}' for x in sorted(set(values),reverse=True)),max(values)/1000,False

def clean_frame(frame):
    frame=frame.copy();before=len(frame);invalid=int((~frame.geometry.is_valid).sum())
    frame.geometry=frame.geometry.map(make_valid)
    frame=frame[frame.geometry.notna() & ~frame.geometry.is_empty].copy()
    frame=frame.drop_duplicates('osm_id').copy(); id_duplicates=before-len(frame)
    frame['type']=frame['power'];frame['name']=frame.get('name',None)
    for col in ['name','operator','voltage']:
        if col not in frame:frame[col]=None
        frame[col]=frame[col].map(lambda v: str(v).strip() if v is not None and str(v).lower() not in ['nan','none',''] else None)
    volts=frame['voltage'].map(standardize_voltage)
    frame['voltage_raw']=frame['voltage'];frame['voltage']=[v[0] for v in volts];frame['voltage_kv']=[v[1] for v in volts]
    frame['voltage_flag']=[v[2] for v in volts]
    frame['missing_name']=frame.name.isna();frame['missing_operator']=frame.operator.isna()
    frame['_geomkey']=frame.geometry.map(lambda g:normalize(g).wkb_hex)
    exact=int(frame.duplicated(['type','_geomkey']).sum())
    frame=frame.drop_duplicates(['type','_geomkey']).drop(columns='_geomkey')
    keep=['osm_id','name','operator','type','voltage','voltage_raw','voltage_kv','voltage_flag','missing_name','missing_operator','geometry']
    return frame[keep],{'raw':before,'invalid_fixed':invalid,'identity_duplicates_removed':id_duplicates,'exact_geometry_duplicates_removed':exact,'clean':len(frame)}

def main():
    state=gpd.read_file(RAW/'adm1.geojson');state=state[state.shapeName=='Selangor'].to_crs(CONFIG['analysis_crs']);state.geometry=state.geometry.map(make_valid)
    districts=gpd.read_file(RAW/'adm2.geojson');districts['shapeName']=districts['shapeName'].replace({'Ulu Langat':'Hulu Langat','Ulu Selangor':'Hulu Selangor'});districts=districts[districts.shapeName.isin(CONFIG['districts'])].to_crs(state.crs)
    districts.geometry=districts.geometry.map(make_valid).intersection(state.geometry.union_all())
    districts=districts.rename(columns={'shapeName':'district'})[['district','geometry']].sort_values('district')
    source_meta=read_json(RAW/'osm_source.json',{'source':'Geofabrik cached extract'})
    suffix='overpass' if source_meta['source'].lower().startswith('overpass') and (RAW/'assets_overpass.geojson').exists() else 'geofabrik'
    frame=gpd.read_file(RAW/f'assets_{suffix}.geojson').to_crs(state.crs)
    frame,report=clean_frame(frame)
    inside=frame.geometry.representative_point().intersects(state.geometry.union_all()) | (frame['type'].isin(['line','minor_line']) & frame.geometry.intersects(state.geometry.union_all()))
    report['outside_removed']=int((~inside).sum());frame=frame[inside].copy()
    # Preserve original footprints; use guaranteed interior points for substation joins.
    subs=frame[frame['type']=='substation'].copy();footprints=subs[subs.geom_type.isin(['Polygon','MultiPolygon'])].copy()
    subs.geometry=subs.geometry.representative_point()
    lines=frame[frame['type'].isin(['line','minor_line'])].copy();lines.geometry=lines.geometry.intersection(state.geometry.union_all())
    lines=lines[~lines.geometry.is_empty & lines.geom_type.isin(['LineString','MultiLineString'])].copy();lines['length_km']=lines.length/1000
    towers=frame[frame['type']=='tower'].copy()
    def assign(gdf):
        pts=gdf.copy();pts.geometry=pts.geometry.representative_point()
        matches=gpd.sjoin(pts[['osm_id','geometry']],districts,predicate='intersects',how='left').sort_values('district').drop_duplicates('osm_id').set_index('osm_id').district
        gdf['district']=gdf.osm_id.map(matches).fillna('Unassigned');return gdf
    subs,lines,towers,footprints=[assign(g) for g in [subs,lines,towers,footprints]]
    rivers=gpd.read_file(RAW/f'rivers_{suffix}.geojson').to_crs(state.crs);rivers.geometry=rivers.geometry.map(make_valid).intersection(state.geometry.union_all())
    rivers=rivers[~rivers.geometry.is_empty & rivers.geom_type.isin(['LineString','MultiLineString'])].drop_duplicates('osm_id')
    rivers=rivers[[c for c in ['osm_id','name','waterway','geometry'] if c in rivers]]
    gpkg=PROCESSED/'clean.gpkg';gpkg.unlink(missing_ok=True)
    for name,g in [('state',state[['shapeName','geometry']]),('districts',districts),('substations',subs),('footprints',footprints),('lines',lines),('towers',towers),('rivers',rivers)]:
        g.to_file(gpkg,layer=name,driver='GPKG')
    report.update({'substations':len(subs),'lines':len(lines),'towers':len(towers),'rivers':len(rivers),'source':suffix,'unassigned_substations':int((subs.district=='Unassigned').sum()),'missing_substation_name':int(subs.missing_name.sum()),'missing_substation_voltage':int(subs.voltage_flag.sum()),'missing_substation_operator':int(subs.missing_operator.sum())})
    atomic_json(PROCESSED/'quality.json',report)
    table=subs.groupby('district').agg(substations=('osm_id','count'),missing_name=('missing_name','sum'),missing_voltage=('voltage_flag','sum'),missing_operator=('missing_operator','sum'))
    text='# Data quality report\n\nGenerated '+now_iso()+' from real '+suffix+' OSM data.\n\n'
    text+='| Measure | Count |\n|---|---:|\n'+''.join(f'| {k.replace("_"," ")} | {v} |\n' for k,v in report.items())
    text+='\n| District | Substations | Missing name | Missing/invalid voltage | Missing operator |\n|---|---:|---:|---:|---:|\n'
    text+=''.join(f'| {d} | '+ ' | '.join(str(int(x)) for x in r)+' |\n' for d,r in table.iterrows())
    text+='\nInvalid geometries are repaired using GEOS make_valid. Stable OSM IDs and exact normalised geometries are deduplicated. Nearby but different assets are retained: proximity is not proof of duplication. Original footprints and OSM IDs are preserved. Unnamed assets display their OSM ID; operator is never assumed to be TNB. Clipped district boundaries can leave boundary gaps; Unassigned is an explicit category. OSM mapping density is not ground-truth inventory completeness.\n'
    (ROOT/'docs/data_quality.md').write_text(text,encoding='utf-8');LOG.info('Cleaning report: %s',report)

if __name__=='__main__':main()
