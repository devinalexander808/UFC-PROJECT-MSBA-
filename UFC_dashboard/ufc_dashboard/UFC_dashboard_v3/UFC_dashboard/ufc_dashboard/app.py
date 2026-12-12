import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import html, re, requests
from bs4 import BeautifulSoup
from urllib.parse import quote, urljoin
from engine import load, fit, fighter_rows, profile, matchup
from live_data import load_live
st.set_page_config(page_title='Fight Lab | UFC Analytics',page_icon='🥊',layout='wide')
st.markdown('''<style>
.stApp {background:#101114;color:#f5f5f5} .block-container{max-width:1200px;padding-top:2rem} [data-testid="stMetric"]{background:#1c1e24;border:1px solid #333640;padding:18px;border-radius:12px} [data-testid="stSidebar"]{background:#17181d} .hero{font-size:42px;font-weight:900;letter-spacing:-2px;line-height:1.1}.eyebrow{color:#a4a8b3;font-size:12px;letter-spacing:2px;font-weight:700}.portrait{height:310px;width:100%;object-fit:contain;background:linear-gradient(135deg,#262932,#111217);border-radius:14px}.fighter{font-size:28px;font-weight:800;margin-top:10px}.statrow{display:grid;grid-template-columns:1fr 1fr 1fr;padding:12px;border-bottom:1px solid #30323a;text-align:center}.prob{display:flex;height:14px;border-radius:8px;overflow:hidden;margin:12px 0}.probnum{display:flex;justify-content:space-between;font-size:42px;font-weight:900}.panel{background:#1c1e24;padding:22px;border-radius:14px;border:1px solid #333640}.muted{color:#a4a8b3;font-size:13px} a{color:#b8cfff!important}
</style>''',unsafe_allow_html=True)
@st.cache_data
def data(): return load()
@st.cache_resource
def trained():
    _,eligible,meta,*_=data(); return fit(eligible,meta)
@st.cache_data(ttl=300)
def histories(): return fighter_rows(live()[0])
@st.cache_data(ttl=300)
def live():
    try: return load_live(data()[0])
    except Exception as exc: return data()[0], [], "Live feed rejected: "+str(exc)
@st.cache_data(ttl=86400,show_spinner=False)
def official(name):
    slug=re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')
    url='https://www.ufc.com/athlete/'+slug
    try:
        response=requests.get(url,timeout=4,headers={'User-Agent':'Mozilla/5.0'})
        response.raise_for_status()
        soup=BeautifulSoup(response.text,'html.parser')
        heading=soup.select_one('h1')
        if not heading or re.sub(r'[^a-z0-9]','',name.lower()) not in re.sub(r'[^a-z0-9]','',heading.get_text().lower()): return None,None
        image=soup.select_one('.hero-profile__image img, .hero-profile img, meta[property="og:image"]')
        src=(image.get('src') or image.get('content') or image.get('data-src')) if image else None
        return response.url,urljoin(response.url,src) if src else None
    except requests.RequestException: return None,None

e,eligible,meta,v,t,imp=data()
st.markdown('<div class="eyebrow">CAL POLY MSBA / MACHINE LEARNING PROJECT</div><div class="hero">FIGHT<span style="color:#ef4444"> LAB</span></div><p class="muted">UFC matchup intelligence · research prototype</p>',unsafe_allow_html=True)
page=st.radio('Navigation',['Fight Predictor','Upcoming Events','Fighter Analytics','Model Performance','Research Insights'],horizontal=True,label_visibility='collapsed')
if page in ['Fight Predictor','Fighter Analytics']:
    rows=histories(); latest=rows.event_date.max()
    with st.expander('Matchup settings',expanded=False):
        date=pd.Timestamp(st.date_input('Information date',value=(latest+pd.Timedelta(days=1)).date(),min_value=pd.Timestamp(meta['cutoff']).date(),max_value=(latest+pd.Timedelta(days=1)).date()))
        weight=st.selectbox('Hypothetical weight class',sorted(eligible.weight_class_clean.dropna().unique()),index=sorted(eligible.weight_class_clean.dropna().unique()).index('Lightweight') if 'Lightweight' in eligible.weight_class_clean.values else 0)
        title=st.checkbox('Title fight')
    known=rows[rows.event_date.lt(date)].drop_duplicates('fighter_id',keep='last'); names=dict(zip(known.fighter_id,known.fighter_name)); ids=sorted(names,key=lambda k:(names[k],k))
    for key,default,idx in [('red_id','Charles Oliveira',0),('blue_id','Justin Gaethje',1)]:
        if st.session_state.get(key) not in ids: st.session_state[key]=next((k for k in ids if names[k]==default),ids[idx])
    def swap(): st.session_state.red_id,st.session_state.blue_id=st.session_state.blue_id,st.session_state.red_id
    a,b=st.columns(2)
    red=a.selectbox('RED CORNER',ids,format_func=lambda k:names[k],key='red_id'); blue=b.selectbox('BLUE CORNER',ids,format_func=lambda k:names[k],key='blue_id')
    st.button('⇄ Swap corners',on_click=swap,use_container_width=True)
    if red==blue: st.warning('Select two different fighters.'); st.stop()
    r=profile(rows,red,date); q=profile(rows,blue,date)
    def card(col,fid,color):
        name=names[fid]; url,img=official(name); safe=html.escape(name)
        with col:
            st.markdown(f'<div style="border-top:4px solid {color};padding-top:12px">',unsafe_allow_html=True)
            if img and img.startswith('https://'):
                st.markdown(f'<img class="portrait" src="{html.escape(img,quote=True)}" alt="{safe}" onerror="this.style.display=\'none\'">',unsafe_allow_html=True)
            else: st.markdown('<div class="portrait" style="display:grid;place-items:center;font-size:64px;color:#777">🥊</div>',unsafe_allow_html=True)
            st.markdown(f'<div class="fighter" style="color:{color}">{safe}</div>',unsafe_allow_html=True)
            st.link_button('Official UFC profile' if url else 'Find fighter on UFC.com',url or 'https://www.ufc.com/search?search='+quote(name),use_container_width=True)
    a,b=st.columns(2); card(a,red,'#ff6268'); card(b,blue,'#65a9ff')
    if page=='Fight Predictor':
        with st.spinner('Preparing model…'): model,metrics=trained()
        p=float(model.predict_proba(matchup(r,q,weight,title,meta['features']))[0,1]); rev=float(1-model.predict_proba(matchup(q,r,weight,title,meta['features']))[0,1])
        st.markdown(f'<div class="panel"><div class="eyebrow">MODEL ESTIMATED WIN PROBABILITY</div><div class="probnum"><span style="color:#ff6268">{p:.1%}</span><span style="color:#65a9ff">{1-p:.1%}</span></div><div class="prob"><div style="width:{p*100}%;background:#e33c46"></div><div style="flex:1;background:#3479df"></div></div><b>Predicted winner: {html.escape(names[red if p>=.5 else blue])}</b><p class="muted">Original red fighter after corner swap: {rev:.1%} · {html.escape(weight)} · as of {date.date()}</p></div>',unsafe_allow_html=True)
        st.caption('Separate random forest refit; estimates are not calibrated guarantees. Hypothetical matchups may be unrealistic.')
    st.subheader('Tale of the tape')
    labels={'age':'Age (years)','height_inches':'Height (in)','reach_inches':'Reach (in)','stance':'Stance','prior_fights':'Recorded fights','prior_win_rate':'Historical win rate','recent_win_rate':'Recent win rate','prior_strike_accuracy':'Striking accuracy','prior_td_accuracy':'Takedown accuracy','prior_sub_avg':'Submission attempts / fight','prior_ctrl_avg':'Control seconds / fight','days_since_last':'Days since last fight'}
    def fmt(k,x):
        if pd.isna(x): return 'Unknown'
        if isinstance(x,str): return html.escape(x)
        return f'{x:.1%}' if 'rate' in k or 'accuracy' in k else f'{x:.1f}'
    st.markdown(''.join(f'<div class="statrow"><b style="color:#ff6268">{fmt(k,r[k])}</b><span class="muted">{label}</span><b style="color:#65a9ff">{fmt(k,q[k])}</b></div>' for k,label in labels.items()),unsafe_allow_html=True)
    st.subheader('Performance profile')
    keys=['prior_win_rate','recent_win_rate','prior_strike_accuracy','prior_td_accuracy']; axes=['Win rate','Recent form','Striking accuracy','Takedown accuracy']
    fig=go.Figure()
    for name,d,color in [(names[red],r,'#ff6268'),(names[blue],q,'#65a9ff')]:
        vals=[d[k] for k in keys]; fig.add_trace(go.Scatterpolar(r=vals+vals[:1],theta=axes+axes[:1],name=name,line_color=color,fill='toself' if all(pd.notna(vals)) else None,connectgaps=False))
    fig.update_layout(template='plotly_dark',polar=dict(radialaxis=dict(range=[0,1],tickformat='.0%')),height=400,margin=dict(l=65,r=65,t=35,b=35)); st.plotly_chart(fig,use_container_width=True)
    st.caption('All axes are actual historical proportions; missing values are not replaced with zero.')
    st.subheader('Recent recorded fights')
    for col,fid in zip(st.columns(2),[red,blue]):
        with col:
            st.markdown('**'+names[fid]+'**'); past=rows[(rows.fighter_id==fid)&(rows.event_date<date)].tail(5).iloc[::-1].copy(); past['Result']=past.win.map({1:'Win',0:'Loss'}).fillna('Other'); st.dataframe(past[['event_date','weight_class_clean','Result']],hide_index=True,use_container_width=True)
    if page=='Fight Predictor':
        st.subheader('Deployed model performance'); cols=st.columns(3)
        for c,(k,val) in zip(cols,metrics.items()): c.metric(k,f'{val:.2%}' if k!='ROC AUC' else f'{val:.3f}')
    st.caption('Recorded histories only. Static profile measurements may not be historical snapshots. UFC images are loaded from official pages when available; no affiliation implied.')
elif page=='Upcoming Events':
    st.subheader('Upcoming UFC events')
    live_rows, cards, status=live()
    st.caption(status)
    st.caption(f"Completed fight coverage through {live_rows.event_date.max().date()}. Model training remains frozen at the original research cutoff.")
    st.link_button('Official UFC event schedule','https://www.ufc.com/events')
    today=pd.Timestamp.now(tz='UTC').tz_localize(None).normalize()
    cards=[x for x in cards if pd.Timestamp(x['date'])>=today]
    if not cards:
        st.info('No verified upcoming cards loaded. Configure an authorized feed; no matchups or probabilities are invented.')
    else:
        event=st.selectbox('Select event',sorted({(x['date'],x['event']) for x in cards}),format_func=lambda x:f'{x[0]} | {x[1]}')
        rows=histories(); model,_=trained()
        date=min(today,live_rows.event_date.max()+pd.Timedelta(days=1))
        for fight in [x for x in cards if (x['date'],x['event'])==event]:
            with st.container(border=True):
                st.caption(str(fight.get('card_section','Fight'))+' | '+fight['weight'])
                a,b=st.columns(2)
                for col,side in [(a,'red'),(b,'blue')]:
                    name=fight[side+'_name']; url,img=official(name)
                    with col:
                        if img: st.image(img,width=150)
                        st.subheader(name)
                        if url: st.link_button('UFC profile',url)
                try:
                    if not fight['corner_confirmed']: raise ValueError('Official corner assignments not confirmed')
                    if fight['red_id']==fight['blue_id']: raise ValueError('Identical fighters')
                    if fight['weight'] not in eligible.weight_class_clean.values: raise ValueError('Unsupported weight class')
                    r=profile(rows,fight['red_id'],date); b=profile(rows,fight['blue_id'],date)
                    p=float(model.predict_proba(matchup(r,b,fight['weight'],fight['title'],meta['features']))[0,1])
                    st.markdown(f'<div class="probnum"><span style="color:#ff6268">{p:.1%}</span><span style="color:#65a9ff">{1-p:.1%}</span></div><div class="prob"><div style="width:{p*100}%;background:#e33c46"></div><div style="flex:1;background:#3479df"></div></div>',unsafe_allow_html=True)
                    st.caption(f'Estimated probability using information before {date.date()}; not a calibrated guarantee.')
                except (ValueError,KeyError) as exc: st.warning('Prediction unavailable: '+str(exc))
elif page=='Model Performance':
    st.subheader('Original archived model comparison'); comp=v.merge(t,on='Model'); metric=st.selectbox('Metric',['balanced_accuracy','Accuracy','Balanced accuracy','ROC AUC','Brier']); st.plotly_chart(px.bar(comp.sort_values(metric),x=metric,y='Model',orientation='h',template='plotly_dark'),use_container_width=True); st.dataframe(comp,hide_index=True); st.caption('Model selected by validation balanced accuracy, not test accuracy. Archived scores are distinct from the live refit.')
else:
    st.subheader('Can pre-fight data predict UFC winners?'); cols=st.columns(4)
    for c,(k,val) in zip(cols,[('Recorded fights',len(e)),('Eligible fights',len(eligible)),('Predictors',len(meta['features'])),('Configurations',len(t))]): c.metric(k,val)
    st.write('Historical corner imbalance motivated a 2010 modeling cutoff. Histories use strictly earlier fights; model selection uses chronological validation.')
    d=e[e.red_win.isin([0,1])]; yearly=d.groupby(d.event_date.dt.year).red_win.mean(); fig=px.line(x=yearly.index,y=yearly.values,markers=True,template='plotly_dark',labels={'x':'Year','y':'Red win rate'}); fig.add_hline(y=.5,line_dash='dash'); fig.update_yaxes(tickformat='.0%'); st.plotly_chart(fig,use_container_width=True)
    st.plotly_chart(px.bar(imp.nlargest(12,'Importance').sort_values('Importance'),x='Importance',y='Feature',orientation='h',template='plotly_dark'),use_container_width=True)
    st.write('Corner assignment is associated with fighter experience; it is not evidence that color causes victory. Incomplete histories, static measurements and imperfect calibration limit predictions.')
