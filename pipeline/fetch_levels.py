"""Refresh JPS observations, preserve provenance and last good values on outages."""
import argparse, csv, math
from datetime import datetime, timezone, timedelta
from urllib.robotparser import RobotFileParser
import geopandas as gpd
from shapely.geometry import Point
from .common import *

JPS='https://infobanjirjps.selangor.gov.my/JPSAPI/api/'
MALAYSIA=timezone(timedelta(hours=8))

def parse_time(value):
    if not value:return None
    try:return datetime.strptime(value,'%d/%m/%Y %H:%M:%S').replace(tzinfo=MALAYSIA).astimezone(timezone.utc)
    except (ValueError,TypeError):return None

def threshold_status(level,alert,warning,danger):
    try:
        nums=[float(v) for v in (level,alert,warning,danger)]
        if not all(math.isfinite(x) for x in nums):return 'unknown'
        level,alert,warning,danger=nums
        if not alert < warning < danger or level < -100:return 'unknown'
        return 'danger' if level>=danger else 'warning' if level>=warning else 'alert' if level>=alert else 'normal'
    except (ValueError,TypeError):return 'unknown'

def normalize_stations(readings,coordinates,now=None):
    now=now or datetime.now(timezone.utc)
    coord={str(x['stationId']):x for x in coordinates}
    result=[]
    for x in readings:
        c=coord.get(str(x['id']),{});observed=parse_time(x.get('lastUpdate'))
        status=threshold_status(x.get('waterLevel'),x.get('wlth_alert'),x.get('wlth_warning'),x.get('wlth_danger'))
        age=(now-observed).total_seconds()/60 if observed else None
        online=x.get('stationStatus')==1
        fresh=bool(online and observed and age is not None and -5<=age<=CONFIG['max_observation_age_minutes'] and status!='unknown')
        try:lat,lon=float(c['latitude']),float(c['longitude']);located=2<lat<5 and 99<lon<103
        except (KeyError,ValueError,TypeError):lat=lon=None;located=False
        result.append({'station_id':str(x.get('stationId') or x['id']),'internal_id':int(x['id']),'name':x['stationName'],'district':x['districtName'].title(),'basin':c.get('mainRiverBasin'),
            'level_m':float(x['waterLevel']) if isinstance(x.get('waterLevel'),(int,float)) and math.isfinite(x['waterLevel']) else None,
            'alert_m':x.get('wlth_alert'),'warning_m':x.get('wlth_warning'),'danger_m':x.get('wlth_danger'),
            'observed_at':observed.isoformat() if observed else None,'fetched_at':now.isoformat(),'age_minutes':round(age,1) if age is not None else None,
            'observed_status':status,'status':status if fresh else 'unknown','fresh':fresh,'online':online,'located':located,'latitude':lat,'longitude':lon,
            'quality': 'fresh' if fresh else 'offline' if not online else 'invalid_thresholds_or_level' if status=='unknown' else 'stale_or_missing_time', 'source':'JPS Selangor'})
    return result

def national_fallback():
    """Respect robots. The current 403 response deliberately fails closed.

    No national live values are inferred from data.gov.my's 2024 snapshot.
    If national terms/robots change, implement and test its current table schema
    explicitly; schema failure must never overwrite the last good JPS cache.
    """
    url='https://publicinfobanjir.water.gov.my/robots.txt'
    r=request(url,attempts=1)
    robot=RobotFileParser();robot.parse(r.text.splitlines())
    page='https://publicinfobanjir.water.gov.my/aras-air/data-paras-air/?state=SEL&lang=en'
    if not robot.can_fetch(SESSION.headers['User-Agent'],page):raise RuntimeError('National fallback disallowed by robots')
    # The feasibility response is a JS-fed HTML page, not a reliable reading table.
    request(page,attempts=1)
    raise RuntimeError('National HTML schema is not a verified numeric feed; retaining last good primary data')

def append_history(stations):
    path=PROCESSED/'levels_history.csv'
    fields=['station_id','internal_id','name','observed_at','fetched_at','level_m','alert_m','warning_m','danger_m','observed_status','online','quality','source']
    rows=list(csv.DictReader(path.open(encoding='utf-8'))) if path.exists() else []
    # Only real source observations, unique by internal station + source timestamp.
    seen={(str(x['internal_id']),x['observed_at']) for x in rows}
    for x in stations:
        key=(str(x['internal_id']),x['observed_at'])
        if x['observed_at'] and key not in seen:
            rows.append({k:x.get(k) for k in fields});seen.add(key)
    cutoff=datetime.now(timezone.utc)-timedelta(days=CONFIG['history_days'])
    rows=[x for x in rows if x['observed_at'] and datetime.fromisoformat(x['observed_at'])>=cutoff]
    rows.sort(key=lambda x:(x['observed_at'],str(x['internal_id'])))
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    tmp.replace(path)

def main(seed=False):
    attempt=now_iso();status_path=PROCESSED/'source_status.json'
    previous=read_json(status_path,{})
    try:
        if seed:
            readings=read_json(RAW/'levels_seed.json')['stations'];coordinates=read_json(RAW/'station_coordinates.json')
        else:
            # Root robots 404 means no directives; a denial must fail closed.
            robots=SESSION.get('https://infobanjirjps.selangor.gov.my/robots.txt',timeout=(10,20))
            LOG.info('GET primary robots HTTP %s',robots.status_code)
            if robots.status_code not in [200,404]:raise RuntimeError(f'Primary robots HTTP {robots.status_code}')
            if robots.status_code==200:
                rp=RobotFileParser();rp.parse(robots.text.splitlines())
                if not rp.can_fetch(SESSION.headers['User-Agent'],JPS+'StationRiverLevels'):raise RuntimeError('Primary robots disallows API')
            import time;time.sleep(3)
            coordinates=request(JPS+'StationRiverLevels',attempts=2).json()
            readings=request(JPS+'StationRiverLevels/GetWLStationData/-1',attempts=2).json()['stations']
            if not readings or not coordinates:raise ValueError('Empty primary response rejected')
            old=read_json(PROCESSED/'stations.json',[])
            if old and len(readings)<len(old)*0.5:raise ValueError('Unexpectedly truncated primary response rejected')
            # Check schema before replacing last good raw data.
            for x in readings:
                for k in ['id','stationName','lastUpdate','waterLevel','wlth_alert','wlth_warning','wlth_danger','stationStatus']:x[k]
            atomic_json(RAW/'station_coordinates.json',coordinates);atomic_json(RAW/'levels_latest.json',{'stations':readings})
        stations=normalize_stations(readings,coordinates)
        if not any(x['fresh'] and x['located'] for x in stations):raise ValueError('No fresh, located, valid primary readings')
        atomic_json(PROCESSED/'stations.json',stations);append_history(stations)
        status={'state':'ok','last_attempt':attempt,'last_success':attempt,'latest_observation':max(x['observed_at'] for x in stations if x['observed_at']),
            'fresh_stations':sum(x['fresh'] and x['located'] for x in stations),'total_records':len(stations),'unlocated':sum(not x['located'] for x in stations),'source':'JPS Selangor','error':None,'seed_run':seed}
    except Exception as ex:
        LOG.exception('River refresh failed; retaining last good cache')
        fallback_error=None
        if not seed:
            try:national_fallback()
            except Exception as fx:fallback_error=str(fx)
        cached=read_json(PROCESSED/'stations.json',[])
        # Freshness is recalculated in analyse_exposure; fetch time never replaces source time.
        status={**previous,'state':'degraded' if cached else 'unavailable','last_attempt':attempt,'error':str(ex),'fallback_error':fallback_error,'source':'JPS Selangor'}
        if not cached:
            atomic_json(status_path,status);raise RuntimeError('No last-good river data available') from ex
    atomic_json(status_path,status)
    LOG.info('River status %s',status)
    if not seed:
        try:
            weather=request('https://api.data.gov.my/weather/warning/',attempts=1).json()
            atomic_json(PROCESSED/'weather.json',{'fetched_at':now_iso(),'source':'MET Malaysia via data.gov.my','warnings':weather,'error':None})
        except Exception as ex:
            weather=read_json(PROCESSED/'weather.json',{'warnings':[]});weather['error']=str(ex);atomic_json(PROCESSED/'weather.json',weather)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',action='store_true',help='Use the actual saved feasibility response, never synthetic data');main(p.parse_args().seed)
