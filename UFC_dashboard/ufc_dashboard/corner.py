import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import accuracy_score, balanced_accuracy_score, roc_auc_score, brier_score_loss
from sklearn.model_selection import TimeSeriesSplit
from engine import matchup, fit, load

def reverse(X):
    out=X.copy()
    for c in X:
        if c.startswith('r_'): out[c]=X['b_'+c[2:]]
        elif c.startswith('b_'): out[c]=X['r_'+c[2:]]
        elif c.endswith('_diff'): out[c]=-X[c]
    return out

def neutral(model,X):
    return (model.predict_proba(X)[:,1]+1-model.predict_proba(reverse(X))[:,1])/2

def predict(model,r,b,weight,title,features):
    return float(neutral(model,matchup(r,b,weight,title,features))[0])

def evaluate():
    _,eligible,meta,*_=load()
    model,_=fit(eligible,meta)
    X=eligible[meta['features']].replace([np.inf,-np.inf],np.nan); y=eligible.red_win.astype(int)
    train=eligible.event_date.lt(meta['cutoff']); dates=eligible.event_date[train].reset_index(drop=True)
    Xt=X[train].reset_index(drop=True); yt=y[train].reset_index(drop=True)
    unique=np.array(sorted(dates.unique())); results=[]
    def compare(a,b,ya,yb,label):
        original=clone(model).fit(a,ya)
        augmented=clone(model).fit(pd.concat([a,reverse(a)],ignore_index=True),pd.concat([ya,1-ya],ignore_index=True))
        for name,est,avg in [('Original',original,False),('Corner-neutral',original,True),('Augmented + neutral',augmented,True)]:
            fn=lambda z: neutral(est,z) if avg else est.predict_proba(z)[:,1]
            p=fn(b); q=fn(reverse(b)); pred=p>=.5
            results.append(dict(Split=label,Model=name,Accuracy=accuracy_score(yb,pred),Balanced_accuracy=balanced_accuracy_score(yb,pred),ROC_AUC=roc_auc_score(yb,p),Brier=brier_score_loss(yb,p),Swap_error=np.mean(abs(p+q-1))))
    for i,(a,b) in enumerate(TimeSeriesSplit(n_splits=5).split(unique),1):
        tr=dates.isin(unique[a]); va=dates.isin(unique[b]); compare(Xt[tr],Xt[va],yt[tr],yt[va],f'Fold {i}')
    compare(X[train],X[~train],y[train],y[~train],'Previously inspected holdout')
    return pd.DataFrame(results)
if __name__=='__main__':
    from pathlib import Path
    result=evaluate(); result.to_csv(Path(__file__).with_name('corner_evaluation.csv'),index=False); print(result.to_string(index=False))
