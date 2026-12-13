"""Key-free Wikipedia schedule with dated offline fallback."""
from pathlib import Path
from datetime import date
import json, re, unicodedata
from urllib.parse import urljoin
import pandas as pd
import requests
from bs4 import BeautifulSoup
import streamlit as st
ROOT=Path(__file__).resolve().parent
INDEX='https://en.wikipedia.org/wiki/List_of_UFC_events'
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',str(s)).casefold() if c.isascii() and c.isalnum())
def get(url):
    r=requests.get(url,headers={'User-Agent':'CalPolyUFCResearchDashboard/1.0 (educational schedule reader)'},timeout=12); r.raise_for_status(); return BeautifulSoup(r.text,'html.parser')
def cells(row):
    for tag in row.select('sup.reference'): tag.decompose()
    return row.find_all(['td','th'],recursive=False)
def text(c): return c.get_text(' ',strip=True)
def parse_card(soup,event,day,url):
    out=[]; section='Fight card'
    for table in soup.select('table.wikitable'):
        for row in table.find_all('tr'):
            c=cells(row); v=[text(x) for x in c]
            if len(v)==1 and 'card' in v[0].lower(): section=v[0]
            if len(v)<4 or v[2].lower() not in ('vs.','vs'): continue
            if not all(v[:4]) or v[1]==v[3] or 'TBD' in (v[1],v[3]): continue
            # Completed rows have a method; never present those as upcoming.
            if len(v)>4 and v[4]: continue
            out.append(dict(event=event,date=day,red_name=v[1],blue_name=v[3],weight=v[0],title=('title' in ' '.join(v[7:]).lower()),card_section=section,source=url))
    return out
@st.cache_data(ttl=86400,show_spinner=False)
def schedule():
    fallback=json.loads((ROOT/'schedule_snapshot.json').read_text()); today=date.today().isoformat()
    try:
        soup=get(INDEX); events=[]
        for table in soup.select('table.wikitable'):
            rows=table.find_all('tr')
            if not rows: continue
            headers=[text(x) for x in cells(rows[0])]
            if headers[:2]!=['Event','Date']: continue
            for row in rows[1:]:
                c=cells(row)
                if len(c)<2: continue
                day=pd.to_datetime(text(c[1]),errors='coerce')
                a=c[0].find('a',href=True)
                if pd.notna(day) and day.date().isoformat()>=today and a and a['href'].startswith(('/wiki/','./')):
                    href=a['href']; url=urljoin(INDEX,href); events.append((day.date().isoformat(),text(c[0]),url))
            break
        result=[]
        for day,event,url in sorted(events)[:5]:
            try: result.extend(parse_card(get(url),event,day,url))
            except requests.RequestException: pass
        if result: return result,'Wikipedia schedule; provisional, check official UFC schedule.'
    except Exception: pass
    return [x for x in fallback if x['date']>=today],'Saved Wikipedia snapshot (2026-12-12); may be stale.'
def cards(base):
    pairs=pd.concat([base[[c+'_fighter_id',c+'_fighter_name']].set_axis(['id','name'],axis=1) for c in ['r','b']]).dropna().drop_duplicates()
    lookup={k:g.id.iloc[0] for k,g in pairs.groupby(pairs.name.map(norm)) if g.id.nunique()==1}
    weights={norm(x):x for x in base.weight_class_clean.dropna().unique()}
    records,status=schedule(); out=[]
    for f in records:
        x=dict(f); x.update(red_id=lookup.get(norm(f['red_name'])),blue_id=lookup.get(norm(f['blue_name'])),weight=weights.get(norm(f['weight']),f['weight'])); out.append(x)
    return out,status
