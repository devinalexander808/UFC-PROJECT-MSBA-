import numpy as np
import pandas as pd
import plotly.graph_objects as go

AXES=['Sig. strikes / min','Strike accuracy','Strike defense','TD accuracy','TD defense','Knockdowns / min']

def metrics(fights,date,weight):
    e=fights.loc[(fights.event_date<pd.Timestamp(date)) & fights.weight_class_clean.eq(weight) & fights.fight_stats_available.eq(1)].copy()
    parts=[]
    for c,o in [('r','b'),('b','r')]:
        d=pd.DataFrame({'id':e[c+'_fighter_id'],'minutes':e.fight_duration_seconds/60,'sl':e[c+'_total_sig_landed'],'sa':e[c+'_total_sig_atmp'],'ol':e[o+'_total_sig_landed'],'oa':e[o+'_total_sig_atmp'],'tl':e[c+'_total_td_success'],'ta':e[c+'_total_td_atmp'],'ot':e[o+'_total_td_success'],'ota':e[o+'_total_td_atmp'],'kd':e[c+'_total_kd']})
        parts.append(d)
    d=pd.concat(parts,ignore_index=True)
    out=[]
    for label,numerator,denominator,defense in zip(AXES,['sl','sl','ol','tl','ot','kd'],['minutes','sa','oa','ta','ota','minutes'],[False,False,True,False,True,False]):
        valid=d[numerator].notna() & d[denominator].notna() & d[numerator].ge(0) & d[denominator].ge(0)
        if denominator=='minutes': valid &= d[denominator].gt(0)
        else: valid &= d[numerator].le(d[denominator])
        g=d.loc[valid].groupby('id'); sums=g[[numerator,denominator]].sum(); ratio=sums[numerator]/sums[denominator].replace(0,np.nan)
        if defense: ratio=1-ratio
        out.append(pd.DataFrame({label:ratio,label+' fights':g.size()}))
    return pd.concat(out,axis=1)

def comparison(fights,date,weight,ids,names):
    m=metrics(fights,date,weight); fig=go.Figure(); records=[]
    for fid,name,color,fill in zip(ids,names,['#ff6268','#65a9ff'],['rgba(255,98,104,.20)','rgba(101,169,255,.20)']):
        scores=[]; hover=[]
        for i,label in enumerate(AXES):
            ref=m.loc[m[label+' fights'].ge(5),label].dropna(); raw=m[label].get(fid,np.nan); n=m[label+' fights'].get(fid,0)
            score=100*((ref<raw).sum()+.5*(ref==raw).sum())/len(ref) if len(ref) and pd.notna(raw) and n>=5 else np.nan
            shown=('Unavailable' if pd.isna(raw) else (f'{raw:.2%}' if i in [1,2,3,4] else f'{raw:.4f}' if i==5 else f'{raw:.2f}'))
            scores.append(score); hover.append(f'{shown} | {int(n) if pd.notna(n) else 0} fights | {len(ref)} reference fighters')
            records.append({'Fighter':name,'Metric':label,'Raw statistic':shown,'Percentile':round(score,1) if pd.notna(score) else None,'Qualifying fights':int(n) if pd.notna(n) else 0,'Reference fighters':len(ref)})
        fig.add_trace(go.Scatterpolar(r=scores+scores[:1],theta=AXES+AXES[:1],name=name,mode='lines+markers',line=dict(color=color,width=3),fill='toself' if np.isfinite(scores).all() else None,fillcolor=fill,connectgaps=False,customdata=hover+hover[:1],hovertemplate='%{theta}<br>Percentile: %{r:.1f}<br>%{customdata}<extra>%{fullData.name}</extra>'))
    fig.update_layout(template='plotly_dark',height=570,margin=dict(l=95,r=95,t=60,b=65),legend=dict(orientation='h',x=.5,xanchor='center',y=1.13),polar=dict(gridshape='linear',radialaxis=dict(range=[0,100],tickvals=[0,25,50,75,100]),angularaxis=dict(direction='clockwise',rotation=90)))
    return fig,pd.DataFrame(records)
