from pathlib import Path
from zipfile import ZipFile
import json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, roc_auc_score
from history import historical_snapshot, recent_snapshot, striking_snapshot, grappling_snapshot

def load():
    with ZipFile(Path(__file__).parent/'ufc_implementation_results.zip') as z:
        meta=json.loads(z.read('model_metadata.json'))
        e=pd.read_csv(z.open('ufc_engineered.csv'),parse_dates=['event_date'])
        v=pd.read_csv(z.open('validation_comparison.csv'))
        t=pd.read_csv(z.open('test_comparison.csv'))
        imp=pd.read_csv(z.open('feature_importance.csv'))
    eligible=e.loc[e.ufc_scope & e.red_win.isin([0,1]) & e.event_date.ge(meta['modeling_start_date'])].sort_values('event_date')
    return e,eligible,meta,v,t,imp

def fit(eligible,meta):
    tr=eligible.event_date.lt(meta['cutoff']); X=eligible[meta['features']].replace([np.inf,-np.inf],np.nan); y=eligible.red_win.astype(int)
    cat=X.select_dtypes(exclude='number').columns.tolist(); num=[c for c in X if c not in cat]
    prep=ColumnTransformer([('numeric',Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True)),('scale',StandardScaler())]),num),('categorical',Pipeline([('impute',SimpleImputer(strategy='constant',fill_value='Unknown')),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),cat)])
    model=Pipeline([('prep',prep),('model',RandomForestClassifier(n_estimators=100,max_depth=5,min_samples_leaf=5,class_weight='balanced',random_state=42,n_jobs=1))]).fit(X.loc[tr],y.loc[tr])
    p=model.predict_proba(X.loc[~tr])[:,1]; pred=model.predict(X.loc[~tr]); yt=y.loc[~tr]
    return model, {'Accuracy':accuracy_score(yt,pred),'Balanced accuracy':balanced_accuracy_score(yt,pred),'ROC AUC':roc_auc_score(yt,p)}

def fighter_rows(e):
    stats=['total_kd','total_sig_landed','total_sig_atmp','total_td_success','total_td_atmp','total_sub_att','total_ctrl_seconds']
    frames=[]
    for c in ['r','b']:
        fields=['fighter_id','fighter_name','dob','height_inches','reach_inches','stance']+stats
        f=e[['fight_id','event_date','red_win','fight_stats_available','weight_class_clean']+[c+'_'+s for s in fields]].rename(columns={c+'_'+s:s for s in fields}).copy()
        f['win']=f.red_win if c=='r' else 1-f.red_win
        f.loc[~f.red_win.isin([0,1]),'win']=np.nan
        f.loc[f.fight_stats_available.ne(1),stats]=np.nan
        frames.append(f)
    return pd.concat(frames,ignore_index=True).sort_values(['event_date','fight_id'])

def profile(rows,fid,date):
    past=rows.loc[rows.fighter_id.eq(fid)&rows.event_date.lt(date)]
    if past.empty: raise ValueError('No recorded fights before prediction date.')
    last=past.iloc[-1]; dob=pd.to_datetime(last.dob,errors='coerce')
    result={'age':(date-dob).days/365.25 if pd.notna(dob) else np.nan,'height_inches':last.height_inches,'reach_inches':last.reach_inches,'stance':last.stance,**historical_snapshot(past,date),**recent_snapshot(past),**striking_snapshot(past),**grappling_snapshot(past)}
    return result

def matchup(r,b,weight,title,features):
    d={'weight_class_clean':weight,'title_fight':int(title)}
    for c,p in [('r',r),('b',b)]: d.update({c+'_'+k:v for k,v in p.items()})
    for f in features:
        if f.endswith('_diff'): d[f]=r[f[:-5]]-b[f[:-5]]
    return pd.DataFrame([{f:d[f] for f in features}]).replace([np.inf,-np.inf],np.nan)
