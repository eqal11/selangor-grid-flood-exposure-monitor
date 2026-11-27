"""Cache licensed static sources; never fill unavailable terrain with invented values."""
import math
import geopandas as gpd
from .common import *

def main():
    for level in [1,2]:
        if not (RAW/f'adm{level}.geojson').exists():
            meta=request(f'https://www.geoboundaries.org/api/current/gbOpen/MYS/ADM{level}/').json()
            atomic_json(RAW/f'adm{level}_metadata.json',meta);download(meta['gjDownloadURL'],RAW/f'adm{level}.geojson')
    state=gpd.read_file(RAW/'adm1.geojson');state=state[state.shapeName=='Selangor']
    w,s,e,n=state.total_bounds
    tiles=[]
    for lat in range(math.floor(s),math.floor(n)+1):
        for lon in range(math.floor(w),math.floor(e)+1):
            # Ocean-only tiles are not provided; select only intersecting land.
            from shapely.geometry import box
            if not state.geometry.intersects(box(lon,lat,lon+1,lat+1)).any():continue
            tile=f'Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM'
            url=f'https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif'
            download(url,RAW/f'{tile}.tif');tiles.append(tile)
    atomic_json(RAW/'dem_tiles.json',{'tiles':tiles,'source':'Copernicus GLO-30 2021','accessed_at':now_iso()})
    if not (RAW/'population_2025_1km.tif').exists():
        meta=request('https://api.worldpop.org/v3/countries/MYS/files?year=2025').json();atomic_json(RAW/'worldpop_metadata.json',meta)
        download(meta['population']['1km'],RAW/'population_2025_1km.tif')
    LOG.info('Static inputs ready: %s', tiles)

if __name__=='__main__':main()
