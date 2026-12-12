"""Optional manually verified, permission-cleared portrait registry. No scraping."""
import csv, html
from pathlib import Path
from urllib.parse import urlparse
import streamlit as st

@st.cache_data(ttl=300)
def registry():
    path=Path(__file__).with_name('fighter_portraits.csv')
    if not path.exists(): return {}
    with path.open(encoding='utf-8-sig',newline='') as f:
        return {r['fighter_name']:r for r in csv.DictReader(f) if r.get('fighter_name') and r.get('verified','').lower()=='yes'}

def official(name):
    r=registry().get(name,{})
    url=r.get('profile_url',''); img=r.get('portrait_url','')
    if urlparse(url).scheme!='https' or urlparse(url).hostname not in {'www.ufc.com','ufc.com'}: url=None
    if urlparse(img).scheme!='https' or not urlparse(img).hostname: img=None
    return url,img

def portrait_html(name,img,color):
    safe=html.escape(name); image=''
    if img:
        image=f'<img src="{html.escape(img,quote=True)}" alt="" style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#181b22">'
    return f'<div style="border-top:3px solid {color};position:relative;height:240px;background:#181b22;border-radius:8px;display:grid;place-items:center;overflow:hidden"><div style="text-align:center;color:#a4a8b3"><svg width="100" height="115" viewBox="0 0 100 115"><circle cx="50" cy="32" r="23" fill="#555b69"/><path d="M5 110 Q5 62 50 62 Q95 62 95 110Z" fill="#555b69"/></svg><br>Portrait unavailable</div>{image}</div><div class="fighter" style="color:{color};text-align:center">{safe}</div>'
