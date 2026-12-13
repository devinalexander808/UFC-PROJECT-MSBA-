"""Server-side UFCalendar adapter. No raw data is committed to GitHub."""
import os, re, unicodedata, threading, logging
log = logging.getLogger("ufcalendar")
from datetime import datetime, timezone
import requests
import pandas as pd
import streamlit as st

@st.cache_resource
def budget():
    return {'lock': threading.RLock(), 'remaining': None, 'month': None, 'calls': 0}

@st.cache_data(ttl=7*86400, show_spinner=False)
def fetch(path, params=()):
    token=st.secrets.get('UFC_FEED_TOKEN',os.getenv('UFC_FEED_TOKEN'))
    if not token: raise ValueError('Configure UFC_FEED_TOKEN in Streamlit Secrets.')
    b=budget()
    with b['lock']:
        month=datetime.now(timezone.utc).strftime('%Y-%m')
        if b['month']!=month: b.update(month=month,remaining=None,calls=0)
        if b['calls']>=85 or (b['remaining'] is not None and b['remaining']<=10): raise ValueError('API quota reserve reached.')
        b['calls']+=1
        r=requests.get('https://api.ufcalendar.com/v1'+path,params=dict(params),headers={'Authorization':'Bearer '+token,'Accept':'application/json'},timeout=20)
        if r.headers.get('X-RateLimit-Remaining','').isdigit(): b['remaining']=int(r.headers['X-RateLimit-Remaining'])
        log.warning('UFCalendar endpoint %s HTTP %s; remaining=%s', path, r.status_code, b['remaining'])
        if r.status_code!=200: raise ValueError(f'UFCalendar HTTP {r.status_code} at {path}')
        return r.json()

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',str(s)).casefold() if c.isascii() and c.isalnum())

def identities(base):
    pairs=pd.concat([base[[c+'_fighter_id',c+'_fighter_name']].set_axis(['id','name'],axis=1) for c in ['r','b']]).dropna().drop_duplicates()
    return {k:g.id.iloc[0] for k,g in pairs.groupby(pairs.name.map(norm)) if g.id.nunique()==1}

@st.cache_data(ttl=7*86400,show_spinner=False)
def roster():
    out=[]; cursor=None; seen=set()
    for _ in range(20):
        p={'org':'ufc','roster_status':'active','limit':'100'}
        if cursor: p['cursor']=cursor
        response=fetch('/fighters',tuple(sorted(p.items())))
        out.extend(x for x in response['data'] if any(y.get('org')=='ufc' and y.get('status')=='active' for y in x.get('roster',[])))
        log.warning('Roster page: %s records; verified active so far: %s; metadata keys: %s', len(response['data']),len(out),list(response.get('meta',{})))
        cursor=response.get('meta',{}).get('pagination',{}).get('next_cursor')
        if not cursor: return out
        if cursor in seen: raise ValueError('Repeated roster cursor')
        seen.add(cursor)
    raise ValueError('Roster pagination incomplete')

def active_ids(base):
    lookup=identities(base); return {lookup[norm(x['name'])]:x for x in roster() if norm(x['name']) in lookup}

def cards(base):
    lookup=identities(base); weights={norm(x):x for x in base.weight_class_clean.dropna().unique()}
    events=fetch('/events',(('org','ufc'),('status','upcoming'),('limit','5')))['data']; out=[]
    for event in events[:5]:
        detail=fetch('/events/'+str(int(event['id'])))['data']
        for f in sorted(detail.get('card',[]),key=lambda x:x.get('ordering') or 999):
            if f.get('status') in ('cancelled','completed','no_contest') or not f.get('fighter_a') or not f.get('fighter_b'): continue
            a,b=f['fighter_a'],f['fighter_b']; w=f.get('weight_class') or 'Unknown'
            out.append(dict(event=detail['title'],date=str(pd.Timestamp(detail['starts_at']).date()),red_id=lookup.get(norm(a['name'])),blue_id=lookup.get(norm(b['name'])),red_name=a['name'],blue_name=b['name'],weight=weights.get(norm(w),w),title=f.get('is_title') is True,corner_confirmed=False,card_section=f.get('card_section'),red_api=a['id'],blue_api=b['id']))
    return out

def photo(api_id):
    if api_id is None: return None
    profile=fetch('/fighters/'+str(int(api_id)))['data']
    for img in profile.get('images') or []:
        url=img.get('url') or img.get('image_url'); artist=img.get('artist'); license=img.get('license'); source=img.get('source_url') or img.get('commons_url') or img.get('file_url')
        if isinstance(url,str) and url.startswith('https://upload.wikimedia.org/') and artist and license and isinstance(source,str) and source.startswith('https://commons.wikimedia.org/'):
            return url,str(artist),str(license),source
    return None
