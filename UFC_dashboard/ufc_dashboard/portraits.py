"""Permission-cleared registry, with optional authorized UFC profile lookup."""
import csv, html, re, unicodedata, logging
from pathlib import Path
from urllib.parse import urlparse, urljoin, quote
import requests
from bs4 import BeautifulSoup
import streamlit as st
log=logging.getLogger(__name__)
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s).casefold() if c.isascii() and c.isalnum())
def slug(s):
    return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
@st.cache_data(ttl=300)
def registry():
    p=Path(__file__).with_name('fighter_portraits.csv')
    if not p.exists(): return {}
    with p.open(encoding='utf-8-sig',newline='') as f:
        return {norm(r['fighter_name']):r for r in csv.DictReader(f) if r.get('fighter_name') and r.get('verified','').lower()=='yes'}
def parse_portrait(body,name,url):
    soup=BeautifulSoup(body,'html.parser'); heading=soup.select_one('h1')
    if not heading or norm(heading.get_text())!=norm(name): return None
    for node in soup.select('.hero-profile__image img, .hero-profile img'):
        for attr in ('data-src','src'):
            src=node.get(attr)
            if not src: continue
            src=urljoin(url,src); p=urlparse(src)
            if p.scheme=='https' and p.hostname and (p.hostname=='ufc.com' or p.hostname.endswith('.ufc.com')) and not re.search(r'logo|placeholder|default|poster',p.path,re.I): return src
    return None
@st.cache_data(ttl=86400,show_spinner=False)
def lookup(name,url):
    try:
        r=requests.get(url,timeout=8,headers={'User-Agent':'CalPolyUFCResearchDashboard/1.0'},allow_redirects=False)
        if r.status_code!=200: log.warning('UFC portrait %s HTTP %s',name,r.status_code); return None
        return parse_portrait(r.text,name,url)
    except requests.RequestException as exc:
        log.warning('UFC portrait %s: %s',name,type(exc).__name__); return None

def official(name):
    r=registry().get(norm(name),{}); url=r.get('profile_url',''); img=r.get('portrait_url','')
    if urlparse(url).scheme!='https' or urlparse(url).hostname not in {'www.ufc.com','ufc.com'}: url='https://www.ufc.com/athlete/'+quote(slug(name))
    if urlparse(img).scheme!='https' or not urlparse(img).hostname: img=None
    # Enable only after obtaining authorization for automated retrieval and display.
    if not img and st.secrets.get('UFC_PORTRAIT_ACCESS_AUTHORIZED',False) is True: img=lookup(name,url)
    return url,img

def portrait_html(name,img,color):
    safe=html.escape(name); image=''
    if img: image=f'<img src="{html.escape(img,quote=True)}" alt="{safe}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#181b22">'
    return f'<div style="border-top:3px solid {color};position:relative;height:240px;background:#181b22;border-radius:8px;display:grid;place-items:center;overflow:hidden"><div style="text-align:center;color:#a4a8b3">Portrait unavailable</div>{image}</div><div class="fighter" style="color:{color};text-align:center">{safe}</div>'
