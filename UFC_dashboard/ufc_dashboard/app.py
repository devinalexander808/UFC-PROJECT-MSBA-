import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from engine import load, fit, fighter_rows, profile, matchup
st.set_page_config(page_title='UFC Fight Predictor',page_icon='🥊',layout='wide')
@st.cache_data
def data(): return load()
@st.cache_resource
def trained():
    _,eligible,meta,*_=data(); return fit(eligible,meta)
@st.cache_data
def histories(): return fighter_rows(data()[0])
e,eligible,meta,v,t,imp=data()
st.sidebar.title('UFC | Analytics')
page=st.sidebar.radio('Explore',['Project Overview','Data Exploration','Model Performance','Fighter Comparison','Fight Predictor'])
st.sidebar.caption('Cal Poly MSBA • Research prototype')
st.title(page)
if page=='Project Overview':
    st.markdown('### Can pre-fight information predict UFC winners?')
    cols=st.columns(4)
    for c,(label,val) in zip(cols,[('Recorded fights',len(e)),('Eligible fights',len(eligible)),('Predictors',len(meta['features'])),('Model configurations',len(t))]): c.metric(label,f'{val:,}')
    st.markdown('We reconstructed fighter histories using strictly earlier dates, excluded direct post-fight predictors, and compared models using expanding chronological validation. The pre-2010 corner imbalance motivated a restricted modeling population.')
    st.subheader('Reference experiment')
    r=t.set_index('Model').loc[meta['selected_model']]; cols=st.columns(3)
    for c,k in zip(cols,['Accuracy','Balanced accuracy','ROC AUC']): c.metric(k,f'{r[k]:.2%}' if k!='ROC AUC' else f'{r[k]:.3f}')
    st.info('Archived metrics describe the original Colab run. Live predictions use a separately refitted random forest; its scores are shown on the predictor page.')
    st.markdown('**Limitations:** incomplete histories, provisional event classification, potentially nonhistorical profile measurements, imperfect calibration and uncertain individual outcomes.')
elif page=='Data Exploration':
    scope=st.radio('Population',['Eligible UFC fights','All decisive records'],horizontal=True)
    d=eligible if scope.startswith('Eligible') else e[e.red_win.isin([0,1])]
    lo,hi=int(d.event_date.dt.year.min()),int(d.event_date.dt.year.max())
    years=st.slider('Years',lo,hi,(lo,hi)); weights=st.multiselect('Weight classes',sorted(d.weight_class_clean.dropna().unique()))
    d=d[d.event_date.dt.year.between(*years)]
    if weights: d=d[d.weight_class_clean.isin(weights)]
    if d.empty: st.warning('No fights match these filters.'); st.stop()
    c1,c2=st.columns(2); c1.metric('Fights',len(d)); c2.metric('Red win rate',f'{d.red_win.mean():.2%}')
    yearly=d.groupby(d.event_date.dt.year).red_win.agg(['mean','size']).reset_index(); yearly.columns=['Year','Red win rate','Fights']
    fig=px.line(yearly,x='Year',y='Red win rate',markers=True,hover_data=['Fights']); fig.add_hline(y=.5,line_dash='dash'); fig.update_yaxes(tickformat='.0%',range=[0,1.05]); st.plotly_chart(fig,use_container_width=True)
    st.plotly_chart(px.histogram(d,y='weight_class_clean',color=d.red_win.map({1:'Red',0:'Blue'}),color_discrete_map={'Red':'#ef4444','Blue':'#3b82f6'},labels={'color':'Winner'}),use_container_width=True)
    st.caption('Recorded corner imbalance is an association, not a causal color effect.')
elif page=='Model Performance':
    comp=v.merge(t,on='Model'); metric=st.selectbox('Metric',['balanced_accuracy','Accuracy','Balanced accuracy','ROC AUC','Brier'])
    st.plotly_chart(px.bar(comp.sort_values(metric,ascending=metric!='Brier'),x=metric,y='Model',orientation='h',color=comp.Model.eq(meta['selected_model']).map({True:'Selected',False:'Other'})),use_container_width=True)
    st.dataframe(comp,hide_index=True,use_container_width=True)
    st.subheader('Reference permutation importance'); st.plotly_chart(px.bar(imp.nlargest(12,'Importance').sort_values('Importance'),x='Importance',y='Feature',orientation='h'),use_container_width=True)
    st.caption('Selection used validation balanced accuracy, not the highest test accuracy. All figures here are archived results.')
else:
    rows=histories(); latest=e.event_date.max(); date=pd.Timestamp(st.date_input('Prediction information date',value=(latest+pd.Timedelta(days=1)).date(),min_value=e.event_date.min().date(),max_value=(latest+pd.Timedelta(days=1)).date()))
    known=rows[rows.event_date.lt(date)].drop_duplicates('fighter_id',keep='last'); names={r.fighter_id:f'{r.fighter_name} · {r.fighter_id[:6]}' for r in known.itertuples()}; ids=sorted(names,key=names.get)
    if len(ids)<2: st.warning('Not enough fighters with earlier records.'); st.stop()
    if 'red_id' not in st.session_state or st.session_state.red_id not in ids: st.session_state.red_id=ids[0]
    if 'blue_id' not in st.session_state or st.session_state.blue_id not in ids: st.session_state.blue_id=ids[1]
    def swap(): st.session_state.red_id,st.session_state.blue_id=st.session_state.blue_id,st.session_state.red_id
    st.button('Swap corners',on_click=swap)
    a,b=st.columns(2); red=a.selectbox('🔴 Red corner',ids,format_func=names.get,key='red_id'); blue=b.selectbox('🔵 Blue corner',ids,format_func=names.get,key='blue_id')
    if red==blue: st.warning('Choose two different fighters.'); st.stop()
    r=profile(rows,red,date); q=profile(rows,blue,date)
    labels={'age':'Age (years)','height_inches':'Height (in)','reach_inches':'Reach (in)','stance':'Stance','prior_fights':'Recorded prior fights','prior_win_rate':'Historical win rate','recent_win_rate':'Recent win rate','prior_strike_accuracy':'Striking accuracy','prior_td_accuracy':'Takedown accuracy','days_since_last':'Days since last fight'}
    def fmt(k,x):
        if pd.isna(x): return 'Unknown'
        if isinstance(x,str): return x
        return f'{x:.1%}' if 'rate' in k or 'accuracy' in k else f'{x:.1f}'
    st.dataframe(pd.DataFrame([{'Red':fmt(k,r[k]),'Characteristic':label,'Blue':fmt(k,q[k])} for k,label in labels.items()]),hide_index=True,use_container_width=True)
    st.caption('Histories use only dates strictly before the selected date. Profile measurements may be static source values. No claim of current roster status.')
    if page=='Fight Predictor':
        weight=st.selectbox('Hypothetical weight class',sorted(eligible.weight_class_clean.dropna().unique())); title=st.checkbox('Title fight')
        st.warning('Hypothetical matchups may not be realistic. Model training uses fights before the archived cutoff; historical-date predictions before that cutoff are not out-of-sample.')
        if st.button('Predict matchup',type='primary'):
            with st.spinner('Preparing prediction model (cached after first use)…'): model,metrics=trained()
            x=matchup(r,q,weight,title,meta['features']); p=float(model.predict_proba(x)[0,1]); rev=float(1-model.predict_proba(matchup(q,r,weight,title,meta['features']))[0,1])
            a,b=st.columns(2); a.metric(names[red],f'{p:.1%}'); b.metric(names[blue],f'{1-p:.1%}')
            fig=go.Figure([go.Bar(x=[p],y=['Win probability'],orientation='h',marker_color='#ef4444',name='Red'),go.Bar(x=[1-p],y=['Win probability'],orientation='h',marker_color='#3b82f6',name='Blue')]); fig.update_layout(barmode='stack',height=160,xaxis=dict(range=[0,1],tickformat='.0%'),margin=dict(l=0,r=0,t=10,b=10)); st.plotly_chart(fig,use_container_width=True)
            st.write(f'Predicted winner: **{names[red if p>=.5 else blue]}**. Same original red fighter after swapping corners: {rev:.1%}.')
            st.subheader('Live refit held-out performance'); cols=st.columns(3)
            for c,(k,val) in zip(cols,metrics.items()): c.metric(k,f'{val:.2%}' if k!='ROC AUC' else f'{val:.3f}')
            st.caption('Separate refit with 100 trees, max depth 5, minimum leaf 5; not the original serialized model. Probabilities are not calibrated guarantees or wagering advice.')
