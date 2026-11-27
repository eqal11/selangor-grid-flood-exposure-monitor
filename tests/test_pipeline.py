from datetime import datetime,timezone,timedelta
import geopandas as gpd
import numpy as np
from shapely.geometry import Point,Polygon
from pipeline.clean_assets import standardize_voltage,clean_frame
from pipeline.fetch_levels import threshold_status,normalize_stations
from pipeline.analyse_exposure import exposure_score,is_fresh
from pipeline.static_flood_index import flood_score

def test_voltage_multivalue_and_unknown():
    assert standardize_voltage('132000;33000')==('132000;33000',132,False)
    assert standardize_voltage('33 kV')[1]==33
    assert standardize_voltage(None)==(None,None,True)
    assert standardize_voltage('unknown')[2]

def test_clean_repairs_deduplicates_and_preserves_unknown_operator():
    invalid=Polygon([(0,0),(2,2),(0,2),(2,0),(0,0)])
    g=gpd.GeoDataFrame({'osm_id':['way/1','way/1','node/2'],'power':['substation']*3,'name':[' A ',' A ',None],'voltage':['33000','33000',None]},geometry=[invalid,invalid,Point(5,5)],crs=3168)
    clean,report=clean_frame(g)
    assert len(clean)==2 and clean.geometry.is_valid.all()
    assert report['identity_duplicates_removed']==1
    assert clean.iloc[0]['name']=='A' and clean.operator.isna().all()
    assert clean.iloc[1]['voltage_flag']

def test_threshold_edges_and_invalid_values():
    assert threshold_status(2,2,3,4)=='alert'
    assert threshold_status(3,2,3,4)=='warning'
    assert threshold_status(4,2,3,4)=='danger'
    assert threshold_status(1.9,2,3,4)=='normal'
    assert threshold_status(3,4,3,2)=='unknown'
    assert threshold_status(None,2,3,4)=='unknown'

def test_old_offline_and_future_readings_are_not_live():
    now=datetime(2026,11,27,9,0,tzinfo=timezone.utc)
    base={'online':True,'observed_status':'danger','observed_at':now.isoformat()}
    assert is_fresh(base,now)
    assert not is_fresh({**base,'observed_at':(now-timedelta(hours=3)).isoformat()},now)
    assert not is_fresh({**base,'online':False},now)
    assert not is_fresh({**base,'observed_at':(now+timedelta(minutes=15)).isoformat()},now)
    assert exposure_score(80,'danger')==86
    assert exposure_score(80,'unknown') is None

def test_coordinate_join_uses_internal_id_and_no_guessed_location():
    now=datetime(2026,11,27,9,0,tzinfo=timezone.utc)
    row={'id':153,'stationId':'001','stationName':'A','districtName':'KLANG','lastUpdate':'27/11/2026 17:00:00','waterLevel':3,'wlth_alert':2,'wlth_warning':3,'wlth_danger':4,'stationStatus':1}
    a=normalize_stations([row],[{'stationId':153,'latitude':'3.0','longitude':'101.5'}],now)[0]
    assert a['station_id']=='001' and a['fresh'] and a['located'] and a['status']=='warning'
    assert not normalize_stations([row],[],now)[0]['located']

def test_terrain_score_direction_and_bounds():
    assert flood_score(0,0,0)==100
    assert flood_score(100,15,2000)==0
    assert flood_score(5,1,100)>flood_score(80,10,1500)
    assert np.all((flood_score(np.array([-10,200]),0,0)>=0)&(flood_score(np.array([-10,200]),0,0)<=100))

def test_source_failure_preserves_last_good_observation(tmp_path,monkeypatch):
    import pipeline.fetch_levels as mod
    import json
    from requests import RequestException
    good=[{'internal_id':153,'observed_at':'2026-11-27T09:00:00+00:00','level_m':1.2}]
    (tmp_path/'stations.json').write_text(json.dumps(good))
    (tmp_path/'source_status.json').write_text(json.dumps({'last_success':'2026-11-27T09:01:00+00:00'}))
    monkeypatch.setattr(mod,'PROCESSED',tmp_path)
    monkeypatch.setattr(mod.SESSION,'get',lambda *a,**kw:type('R',(),{'status_code':404})())
    def fail(*a,**kw):raise RequestException('Simulated outage in a unit test')
    monkeypatch.setattr(mod,'request',fail);monkeypatch.setattr(mod,'national_fallback',fail)
    monkeypatch.setattr('time.sleep',lambda _:None)
    mod.main()
    assert json.loads((tmp_path/'stations.json').read_text())==good
    status=json.loads((tmp_path/'source_status.json').read_text())
    assert status['state']=='degraded' and status['last_success']=='2026-11-27T09:01:00+00:00'
