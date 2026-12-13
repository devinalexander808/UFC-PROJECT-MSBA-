"""Licensed portrait fallback; no UFCalendar quota used by Wikimedia lookup."""
import html
import logging
import re
import unicodedata
from urllib.parse import urlparse
import requests
import streamlit as st

LOG = logging.getLogger('ufcalendar')
HEADERS = {'User-Agent': 'CalPoly-UFC-FightPredictor/1.0 (https://github.com/devinalexander808/UFC-PROJECT-MSBA-)'}

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s).casefold() if c.isascii() and c.isalnum())

def plain(s):
    return html.unescape(re.sub(r'<[^>]*>', '', str(s or ''))).strip()

def get_json(url, params):
    r = requests.get(url, params=params, headers=HEADERS, timeout=8)
    r.raise_for_status()
    return r.json()

def https_host(url, host):
    return isinstance(url, str) and urlparse(url).scheme == 'https' and urlparse(url).hostname == host

@st.cache_data(ttl=7*86400, show_spinner=False, max_entries=1000)
def commons_photo(name):
    # Require a matching article title and MMA biography, not a generic image search.
    titles = [name, name+' (fighter)', name+' (mixed martial artist)']
    data = get_json('https://en.wikipedia.org/w/api.php', {
        'action':'query','format':'json','formatversion':2,'redirects':1,
        'titles':'|'.join(titles),'prop':'extracts|pageimages|pageprops',
        'exintro':1,'explaintext':1,'piprop':'name','pilicense':'free'})
    candidates = []
    for page in data.get('query',{}).get('pages',[]):
        title = re.sub(r'\s*\([^)]*\)$','',page.get('title',''))
        if page.get('missing') or 'disambiguation' in page.get('pageprops',{}): continue
        if norm(title) != norm(name): continue
        if not re.search(r'mixed martial art|\bMMA\b|Ultimate Fighting Championship',page.get('extract',''),re.I): continue
        if page.get('pageimage'): candidates.append(page['pageimage'])
    if len(set(candidates)) != 1: return None
    data = get_json('https://commons.wikimedia.org/w/api.php', {
        'action':'query','format':'json','formatversion':2,'titles':'File:'+candidates[0],
        'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':480})
    for page in data.get('query',{}).get('pages',[]):
        for info in page.get('imageinfo',[]):
            m=info.get('extmetadata',{})
            val=lambda k: plain(m.get(k,{}).get('value'))
            license=val('LicenseShortName'); artist=val('Artist'); source=info.get('descriptionurl'); url=info.get('thumburl') or info.get('url')
            if not (https_host(url,'upload.wikimedia.org') and https_host(source,'commons.wikimedia.org')): continue
            if not artist or not re.fullmatch(r'CC BY(?:-SA)? [1-4]\.0|CC0(?: 1\.0)?|Public domain',license,re.I): continue
            return url,artist,license,source
    return None

def resolve_photo(name, api_id=None, use_api=False):
    if use_api and api_id is not None:
        try:
            from ufcalendar_feed import photo
            image=photo(api_id)
            if image: return image
        except Exception as exc:
            LOG.warning('Provider portrait lookup failed: %s',type(exc).__name__)
    try:
        return commons_photo(name)
    except Exception as exc:
        LOG.warning('Wikimedia portrait lookup failed: %s',type(exc).__name__)
        return None
