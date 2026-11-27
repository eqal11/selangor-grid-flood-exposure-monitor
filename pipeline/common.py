from __future__ import annotations
import json, logging, os, time
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW, PROCESSED, WEB = ROOT/'data/raw', ROOT/'data/processed', ROOT/'web/data'
CONFIG = json.loads((ROOT/'config.json').read_text(encoding='utf-8-sig'))
for p in [RAW, PROCESSED, WEB, ROOT/'logs']: p.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', handlers=[logging.FileHandler(ROOT/'logs/pipeline.log', encoding='utf-8'), logging.StreamHandler()])
LOG = logging.getLogger('grid_flood')
SESSION = requests.Session()
SESSION.headers['User-Agent'] = os.getenv('GIS_USER_AGENT', 'SelangorGridFloodExposureMonitor/1.0 (open GIS portfolio; 30-minute public-data refresh)')
_last_request = 0.0

def now_iso(): return datetime.now(timezone.utc).isoformat()

def atomic_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')), encoding='utf-8')
    tmp.replace(path)

def read_json(path, default=None):
    return json.loads(Path(path).read_text(encoding='utf-8-sig')) if Path(path).exists() else default

def request(url, *, params=None, timeout=(15, 60), attempts=2, stream=False):
    """Serial, identified requests; bounded retries, TLS verification, no bypasses."""
    global _last_request
    for attempt in range(attempts):
        time.sleep(max(0, 3-(time.monotonic()-_last_request)))
        _last_request = time.monotonic()
        try:
            r = SESSION.get(url, params=params, timeout=timeout, stream=stream)
            LOG.info('GET %s HTTP %s', r.url, r.status_code)
            if r.status_code in (429, 502, 503, 504) and attempt+1 < attempts:
                time.sleep(min(60, max(5 * 2**attempt, int(r.headers.get('Retry-After','0')) if r.headers.get('Retry-After','0').isdigit() else 0)))
                continue
            r.raise_for_status(); return r
        except requests.RequestException:
            if attempt+1 == attempts: raise
            time.sleep(5 * 2**attempt)
    raise RuntimeError('request exhausted')

def download(url, target):
    target = Path(target)
    if target.exists(): return target
    r = request(url, stream=True); tmp=target.with_suffix(target.suffix+'.part')
    with tmp.open('wb') as f:
        for chunk in r.iter_content(1024*1024): f.write(chunk)
    tmp.replace(target); return target

def classification(score):
    if score is None: return 'Unknown'
    return 'High' if score >= 65 else 'Medium' if score >= 35 else 'Low'
