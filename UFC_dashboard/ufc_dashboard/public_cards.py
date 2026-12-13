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
    fallback=[x for x in fallback if x['date']>=today]
    events={}; result=[]; failed=[]; empty=[]
    try:
        soup=get(INDEX)
        for table in soup.select('table.wikitable'):
            rows=table.find_all('tr')
            if not rows: continue
            headers=[text(x).lower() for x in cells(rows[0])]
            if 'event' not in headers or 'date' not in headers: continue
            ei,di=headers.index('event'),headers.index('date')
            for row in rows[1:]:
                c=cells(row)
                if len(c)<=max(ei,di): continue
                day=pd.to_datetime(text(c[di]),errors='coerce')
                a=c[ei].find('a',href=True)
                if pd.notna(day) and day.date().isoformat()>=today and a and a['href'].startswith(('/wiki/','./')):
                    url=urljoin(INDEX,a['href']); events[url]=(day.date().isoformat(),text(c[ei]))
        for url,(day,event) in sorted(events.items(),key=lambda x:x[1]):
            try:
                card=parse_card(get(url),event,day,url)
                if card: result.extend(card)
                else: empty.append(event)
            except Exception: failed.append(event)
        if events:
            # Do not mix stale fights into successfully refreshed cards.
            missing=set(failed+empty)
            result.extend(dict(x, snapshot=True) for x in fallback if x['event'] in missing)
            return result, f'Wikipedia: {len(events)} future events discovered; {len(failed)} fetch failures; {len(empty)} cards without parsed matchups. Unavailable cards: '+', '.join(failed+empty)+'. Check UFC official schedule.'
    except Exception as exc:
        return fallback,'Saved snapshot (2026-12-12); live schedule failed: '+type(exc).__name__
    return fallback,'Saved snapshot (2026-12-12); no future event links parsed.'

def cards(base):
    pairs=pd.concat([base[[c+'_fighter_id',c+'_fighter_name']].set_axis(['id','name'],axis=1) for c in ['r','b']]).dropna().drop_duplicates()
    lookup={k:g.id.iloc[0] for k,g in pairs.groupby(pairs.name.map(norm)) if g.id.nunique()==1}
    weights={norm(x):x for x in base.weight_class_clean.dropna().unique()}
    records,status=schedule(); out=[]
    for f in records:
        x=dict(f); x.update(red_id=lookup.get(norm(f['red_name'])),blue_id=lookup.get(norm(f['blue_name'])),weight=weights.get(norm(f['weight']),f['weight'])); out.append(x)
    return out,status
