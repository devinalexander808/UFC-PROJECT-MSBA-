import os,json,tempfile
from pathlib import Path
import requests
from engine import load
from live_data import load_live,ROOT
url=os.environ.get('UFC_FEED_URL','')
if not url.startswith('https://'): raise SystemExit('Configure an authorized HTTPS normalized feed first.')
headers={}
if os.environ.get('UFC_FEED_TOKEN'): headers['Authorization']='Bearer '+os.environ['UFC_FEED_TOKEN']
r=requests.get(url,headers=headers,timeout=45); r.raise_for_status(); payload=r.json()
path=ROOT/'live_feed.json'; old=path.read_bytes() if path.exists() else None
# Feed must contain the complete post-cutoff history, not just the latest event.
if old:
    prior=json.loads(old); assert {x['fight_id'] for x in prior['completed']} <= {x['fight_id'] for x in payload['completed']}, 'Feed dropped historical fights'
try:
    path.write_text(json.dumps(payload,indent=2)); load_live(load()[0])
except Exception:
    if old is None: path.unlink(missing_ok=True)
    else: path.write_bytes(old)
    raise
print('Validated feed saved.')
