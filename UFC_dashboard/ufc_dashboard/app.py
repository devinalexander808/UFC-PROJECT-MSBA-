import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import html, re, logging
log = logging.getLogger("ufcalendar")
from portraits import official, portrait_html
from urllib.parse import quote
from engine import load, fit, fighter_rows, profile, matchup
from live_data import load_live
from ufcalendar_feed import active_ids
from public_cards import cards as public_cards
from portrait_lookup import resolve_photo
from corner import predict, neutral
from radar import comparison
from fight_cards import history_html
st.set_page_config(page_title='Fight Lab | UFC Analytics',page_icon='🥊',layout='wide')
st.markdown('''<style>
.stApp {background:#101114;color:#f5f5f5} .block-container{max-width:1200px;padding-top:2rem} [data-testid="stMetric"]{background:#1c1e24;border:1px solid #333640;padding:18px;border-radius:12px} [data-testid="stSidebar"]{background:#17181d} .hero{font-size:32px;font-weight:900;letter-spacing:-1px;line-height:1.1}.eyebrow{color:#a4a8b3;font-size:12px;letter-spacing:2px;font-weight:700}.portrait{height:240px;width:100%;object-fit:contain;background:linear-gradient(135deg,#262932,#111217);border-radius:14px}.fighter{font-size:28px;font-weight:800;margin-top:10px}.statrow{display:grid;grid-template-columns:1fr 1fr 1fr;padding:8px;border-bottom:1px solid #30323a;text-align:center}.prob{display:flex;height:14px;border-radius:8px;overflow:hidden;margin:12px 0}.probnum{display:flex;justify-content:space-between;font-size:42px;font-weight:900}.panel{background:#1c1e24;padding:22px;border-radius:14px;border:1px solid #333640}.muted{color:#a4a8b3;font-size:13px} a{color:#b8cfff!important}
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
e,eligible,meta,v,t,imp=data()
st.markdown('<div class="eyebrow">CAL POLY MSBA / MACHINE LEARNING PROJECT</div><div class="hero">UFC <span style="color:#ef4444">FIGHT PREDICTOR</span></div><p class="muted">UFC matchup intelligence · research prototype</p>',unsafe_allow_html=True)
st.caption('Build 5 · Public schedule and local portraits')
page=st.radio('Navigation',['Fight Predictor','Upcoming Events','Model Performance'],horizontal=True,label_visibility='collapsed')
if page=='Fight Predictor':
    rows=histories(); latest=rows.event_date.max()
    weights=sorted(eligible.weight_class_clean.dropna().unique())
    wcol=st.container()
    weight=wcol.selectbox('WEIGHT CLASS',weights,index=weights.index('Lightweight') if 'Lightweight' in weights else 0)
    with st.expander('Advanced matchup options'):
        dcol,tcol=st.columns([2,1])
        date=pd.Timestamp(dcol.date_input('INFORMATION DATE',value=(latest+pd.Timedelta(days=1)).date(),min_value=pd.Timestamp(meta['cutoff']).date(),max_value=(latest+pd.Timedelta(days=1)).date()))
        title=tcol.checkbox('Title fight')
    known=rows[rows.event_date.lt(date)&rows.weight_class_clean.eq(weight)].drop_duplicates('fighter_id',keep='last'); names=dict(zip(known.fighter_id,known.fighter_name)); ids=sorted(names,key=lambda k:(names[k],k))
    try:
        active=active_ids(e); ids=[k for k in ids if k in active]
        st.caption(f'Active roster: UFCalendar · {len(active)} matched fighters · {len(ids)} in selected division.')
    except Exception as exc:
        st.warning('Active roster unavailable; showing historical fighters, not a verified current roster.')
    if len(ids)<2: st.info('Not enough recorded fighters in this division.'); st.stop()
    for key,default,idx in [('red_id','Charles Oliveira',0),('blue_id','Justin Gaethje',1)]:
        if st.session_state.get(key) not in ids: st.session_state[key]=next((k for k in ids if names[k]==default),ids[idx])
    def swap(): st.session_state.red_id,st.session_state.blue_id=st.session_state.blue_id,st.session_state.red_id
    a,b=st.columns(2)
    red=a.selectbox('RED CORNER',ids,format_func=lambda k:names[k],key='red_id'); blue=b.selectbox('BLUE CORNER',ids,format_func=lambda k:names[k],key='blue_id')
    st.button('⇄ Swap corners',on_click=swap,width='stretch')
    if red==blue: st.warning('Select two different fighters.'); st.stop()
    r=profile(rows,red,date); q=profile(rows,blue,date)
    def card(col,fid,color):
        name=names[fid]; url,img=official(name); safe=html.escape(name)
        with col:
            image=resolve_photo(name)
            st.markdown(portrait_html(name,image[0] if image else img,color),unsafe_allow_html=True)
            if image:
                st.caption('Photo: '+image[1]+' · '+image[2]); st.markdown('[Photo source]('+image[3]+') · [License]('+('https://creativecommons.org/publicdomain/zero/1.0/' if image[2]=='CC0 1.0' else 'https://creativecommons.org/licenses/by-sa/4.0/')+')')
            st.link_button('Official UFC profile' if url else 'Find fighter on UFC.com',url or 'https://www.ufc.com/search?search='+quote(name),width='stretch')
    a,b=st.columns(2); card(a,red,'#ff6268'); card(b,blue,'#65a9ff')
    if page=='Fight Predictor':
        with st.spinner('Preparing model…'): model,metrics=trained()
        p=predict(model,r,q,weight,title,meta['features'])
        st.markdown(f'<div class="panel"><div class="eyebrow">MODEL ESTIMATED WIN PROBABILITY</div><div class="probnum"><span style="color:#ff6268">{p:.1%}</span><span style="color:#65a9ff">{1-p:.1%}</span></div><div class="prob"><div style="width:{p*100}%;background:#e33c46"></div><div style="flex:1;background:#3479df"></div></div><b>Predicted winner: {html.escape(names[red if p>=.5 else blue])}</b><p class="muted">Corner-neutral average of both orientations · {html.escape(weight)} · as of {date.date()}</p></div>',unsafe_allow_html=True)
        st.caption('Corner-neutral random forest refit; estimates are not calibrated guarantees. Hypothetical matchups may be unrealistic.')
    st.subheader('Tale of the tape')
    labels={'prior_wins':'Recorded wins','prior_losses':'Recorded losses','age':'Age (years)','height_inches':'Height (in)','reach_inches':'Reach (in)','stance':'Stance','prior_fights':'Recorded fights','prior_win_rate':'Historical win rate','recent_win_rate':'Recent win rate','prior_strike_accuracy':'Striking accuracy','prior_td_accuracy':'Takedown accuracy','prior_sub_avg':'Submission attempts / fight','prior_ctrl_avg':'Control seconds / fight','days_since_last':'Days since last fight'}
    def fmt(k,x):
        if pd.isna(x): return 'Unknown'
        if isinstance(x,str): return html.escape(x)
        return f'{x:.1%}' if 'rate' in k or 'accuracy' in k else f'{x:.1f}'
    st.markdown(''.join(f'<div class="statrow"><b style="color:#ff6268">{fmt(k,r[k])}</b><span class="muted">{label}</span><b style="color:#65a9ff">{fmt(k,q[k])}</b></div>' for k,label in labels.items()),unsafe_allow_html=True)
    st.subheader('Fighter performance comparison')
    fig, detail = comparison(live()[0],date,weight,[red,blue],[names[red],names[blue]])
    st.plotly_chart(fig,width='stretch')
    st.caption(f'{weight} fights strictly before {date.date()}. Percentiles use a common division reference with at least five qualifying fights per metric. Raw values may be available even when percentile is withheld. Missing values are not zero.')
    st.dataframe(detail.pivot(index='Metric',columns='Fighter',values='Raw statistic').reindex(detail.Metric.unique()),width='stretch')
    st.subheader('Recent fight history')
    st.markdown(history_html(live()[0], date, red, blue, names[red], names[blue]), unsafe_allow_html=True)
    st.caption('W = Win · L = Loss · D = Draw · NC = No contest · ? = Unavailable. Most recent first; all recorded divisions.')
    if page=='Fight Predictor':
        st.subheader('Original refit performance (before corner averaging)'); cols=st.columns(3)
        for c,(k,val) in zip(cols,metrics.items()): c.metric(k,f'{val:.2%}' if k!='ROC AUC' else f'{val:.3f}')
    st.caption('Recorded histories only. Static profile measurements may not be historical snapshots. Portraits use verified registry entries when available; no affiliation implied.')
elif page=='Upcoming Events':
    st.subheader('Upcoming UFC events')
    live_rows, cards, status=live()
    try:
        cards,status=public_cards(e)
    except Exception as exc:
        st.warning("Schedule unavailable: "+str(exc))
    st.caption(status)
    st.caption(f"Completed fight coverage through {live_rows.event_date.max().date()}. Model training remains frozen at the original research cutoff.")
    st.link_button('Official UFC event schedule','https://www.ufc.com/events')
    today=pd.Timestamp.now(tz='UTC').tz_localize(None).normalize()
    cards=[x for x in cards if pd.Timestamp(x['date'])>=today]
    if not cards:
        st.info('No verified upcoming cards loaded. Configure an authorized feed; no matchups or probabilities are invented.')
    else:
        event=st.selectbox('Select event',sorted({(x['date'],x['event']) for x in cards}),format_func=lambda x:f'{x[0]} | {x[1]}')
        st.checkbox("Load available event portraits (no UFCalendar quota)",key="load_event_photos",value=True)
        rows=histories(); model,_=trained()
        date=today
        for fight in [x for x in cards if (x['date'],x['event'])==event]:
            with st.container(border=True):
                st.caption(str(fight.get('card_section','Fight'))+' | '+fight['weight'])
                if fight.get('source'): st.link_button('Schedule source',fight['source'])
                a,b=st.columns(2)
                for col,side in [(a,'red'),(b,'blue')]:
                    name=fight[side+'_name']; url,img=official(name)
                    image=resolve_photo(name) if st.session_state.get("load_event_photos",True) else None
                    if image: img=image[0]
                    with col:
                        st.markdown(portrait_html(name,img,'#ff6268' if side=='red' else '#65a9ff'),unsafe_allow_html=True)
                        if image:
                            st.caption("Photo: "+image[1]+" · "+image[2]); st.markdown("[Photo source]("+image[3]+") · [License]("+("https://creativecommons.org/publicdomain/zero/1.0/" if image[2]=="CC0 1.0" else "https://creativecommons.org/licenses/by-sa/4.0/")+")")
                        if url: st.link_button('UFC profile',url)
                try:
                    # Corner-neutral predictions do not require confirmed corners.
                    if fight['red_id'] is None or fight['blue_id'] is None: raise ValueError('Fighter identity not matched to historical dataset')
                    if fight['red_id']==fight['blue_id']: raise ValueError('Identical fighters')
                    if fight['weight'] not in eligible.weight_class_clean.values: raise ValueError('Unsupported weight class')
                    r=profile(rows,fight['red_id'],date); b=profile(rows,fight['blue_id'],date)
                    p=predict(model,r,b,fight['weight'],fight['title'],meta['features'])
                    st.markdown(f'<div class="probnum"><span style="color:#ff6268">{p:.1%}</span><span style="color:#65a9ff">{1-p:.1%}</span></div><div class="prob"><div style="width:{p*100}%;background:#e33c46"></div><div style="flex:1;background:#3479df"></div></div>',unsafe_allow_html=True)
                    st.caption(f'Estimated probability as of {date.date()}; recorded data through {live_rows.event_date.max().date()}. Not a calibrated guarantee.')
                    with st.expander('Fighting style comparison'):
                        fig, detail = comparison(live_rows,date,fight['weight'],[fight['red_id'],fight['blue_id']],[fight['red_name'],fight['blue_name']])
                        st.plotly_chart(fig,width='stretch',key='radar_'+str(fight['red_id'])+'_'+str(fight['blue_id']))
                        st.dataframe(detail,hide_index=True)
                except (ValueError,KeyError) as exc: st.warning('Prediction unavailable: '+str(exc))
elif page=='Model Performance':
    from pathlib import Path
    evaluation=Path(__file__).with_name('corner_evaluation.csv')
    if evaluation.exists():
        scores=pd.read_csv(evaluation); st.subheader('Corner-neutral evaluation'); st.dataframe(scores,hide_index=True); st.caption('Previously inspected holdout is exploratory, not a fresh independent test.')
    st.subheader('Original archived model comparison'); comp=v.merge(t,on='Model'); metric=st.selectbox('Metric',['balanced_accuracy','Accuracy','Balanced accuracy','ROC AUC','Brier']); st.plotly_chart(px.bar(comp.sort_values(metric),x=metric,y='Model',orientation='h',template='plotly_dark'),width='stretch'); st.dataframe(comp,hide_index=True); st.caption('Model selected by validation balanced accuracy, not test accuracy. Archived scores are distinct from the live refit.')
    with st.expander('Methodology and limitations'):
        st.write('Historical corner imbalance motivated a 2010 modeling cutoff. Histories use strictly earlier fights; model selection uses chronological validation. Incomplete histories, static measurements and imperfect calibration limit predictions.')
        st.plotly_chart(px.bar(imp.nlargest(12,'Importance').sort_values('Importance'),x='Importance',y='Feature',orientation='h',template='plotly_dark'),width='stretch')
