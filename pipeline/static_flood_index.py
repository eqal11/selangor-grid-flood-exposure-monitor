import math
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.features import rasterize, shapes
from rasterio.transform import from_origin
from rasterio.mask import mask
from scipy.ndimage import distance_transform_edt
from shapely.geometry import shape, mapping
from .common import *

def flood_score(elevation, slope, river_distance):
    w=CONFIG['static_weights']
    return 100*(w['elevation']*np.clip(1-np.asarray(elevation)/100,0,1)+w['slope']*np.clip(1-np.asarray(slope)/15,0,1)+w['river_distance']*np.clip(1-np.asarray(river_distance)/2000,0,1))

def main():
    state=gpd.read_file(PROCESSED/'clean.gpkg',layer='state');rivers=gpd.read_file(PROCESSED/'clean.gpkg',layer='rivers')
    res=CONFIG['raster_resolution_m'];w,s,e,n=state.total_bounds;w=math.floor(w/res)*res;n=math.ceil(n/res)*res
    width=math.ceil((e-w)/res);height=math.ceil((n-s)/res);transform=from_origin(w,n,res,res)
    dem=np.full((height,width),np.nan,dtype='float32')
    files=list(RAW.glob('Copernicus*DEM.tif'))
    if not files:raise FileNotFoundError('No real DEM tiles. Run pipeline.prepare_sources.')
    for tile in files:
        with rasterio.open(tile) as src:
            temp=np.full_like(dem,np.nan)
            reproject(rasterio.band(src,1),temp,src_transform=src.transform,src_crs=src.crs,dst_transform=transform,dst_crs=state.crs,src_nodata=src.nodata,dst_nodata=np.nan,resampling=Resampling.bilinear)
            use=np.isfinite(temp);dem[use]=temp[use]
    inside=rasterize([(g,1) for g in state.geometry],out_shape=dem.shape,transform=transform).astype(bool)
    gy,gx=np.gradient(dem,res);slope=np.degrees(np.arctan(np.hypot(gx,gy)))
    river=rasterize([(g,1) for g in rivers.geometry],out_shape=dem.shape,transform=transform,all_touched=True).astype(bool)
    if not river.any():raise ValueError('No real waterways rasterized')
    distance=distance_transform_edt(~river,sampling=res)
    score=flood_score(dem,slope,distance).astype('float32');valid=inside & np.isfinite(score);score[~valid]=-9999
    profile={'driver':'GTiff','width':width,'height':height,'count':1,'dtype':'float32','crs':state.crs,'transform':transform,'nodata':-9999,'compress':'deflate'}
    for name,array in [('elevation',dem),('slope',slope),('river_distance',distance),('susceptibility',score)]:
        a=np.asarray(array,dtype='float32').copy();a[~valid]=-9999
        with rasterio.open(PROCESSED/f'{name}.tif','w',**profile) as dst:dst.write(a,1)
    classes=np.zeros_like(score,dtype='uint8');classes[valid]=np.where(score[valid]>=65,3,np.where(score[valid]>=35,2,1))
    polygons=[{'geometry':shape(g),'class':['Unknown','Low','Medium','High'][int(v)],'class_id':int(v)} for g,v in shapes(classes,mask=valid,transform=transform)]
    polys=gpd.GeoDataFrame(polygons,crs=state.crs).dissolve(by='class',as_index=False)
    polys.geometry=polys.geometry.simplify(60,preserve_topology=True)
    polys.to_file(PROCESSED/'static.gpkg',layer='susceptibility',driver='GPKG')
    with rasterio.open(PROCESSED/'susceptibility.tif') as src:
        subs=gpd.read_file(PROCESSED/'clean.gpkg',layer='substations')
        values=[float(v[0]) for v in src.sample([(g.x,g.y) for g in subs.geometry])]
        subs['static_score']=[round(v,2) if v!=-9999 and math.isfinite(v) else None for v in values]
        subs['static_class']=subs.static_score.map(lambda v:classification(float(v)) if np.isfinite(v) else 'Unknown')
        for field in ['elevation','slope','river_distance']:
            with rasterio.open(PROCESSED/f'{field}.tif') as r:
                subs[field]=[round(float(v[0]),2) if v[0]!=-9999 else None for v in r.sample([(g.x,g.y) for g in subs.geometry])]
        subs.to_file(PROCESSED/'static.gpkg',layer='substations',driver='GPKG')
        lines=gpd.read_file(PROCESSED/'clean.gpkg',layer='lines')
        values=[]
        for g in lines.geometry:
            points=[g.interpolate(float(d)) for d in np.linspace(0,g.length,max(2,math.ceil(g.length/250)+1))]
            samples=[float(v[0]) for v in src.sample([(p.x,p.y) for p in points]) if v[0]!=-9999]
            values.append(round(float(np.percentile(samples,90)),2) if samples else None)
        lines['static_score']=values;lines['static_class']=[classification(v) for v in values]
        lines.to_file(PROCESSED/'static.gpkg',layer='lines',driver='GPKG')
    districts=gpd.read_file(PROCESSED/'clean.gpkg',layer='districts');population=[]
    with rasterio.open(RAW/'population_2025_1km.tif') as src:
        for geom in districts.to_crs(src.crs).geometry:
            a,_=mask(src,[mapping(geom)],crop=True,filled=False)
            population.append(round(float(a.sum())))
    districts['population_2025']=population;districts.to_file(PROCESSED/'static.gpkg',layer='districts',driver='GPKG')
    summary={'generated_at':now_iso(),'resolution_m':res,'valid_cells':int(valid.sum()),'uncovered_land_cells':int((inside & ~valid).sum()),'coverage_pct':round(100*valid.sum()/inside.sum(),3),'class_cells':{c:int((classes==i).sum()) for i,c in [(1,'Low'),(2,'Medium'),(3,'High')]}}
    atomic_json(PROCESSED/'static_metadata.json',summary);LOG.info('Static terrain %s',summary)

if __name__=='__main__':main()
