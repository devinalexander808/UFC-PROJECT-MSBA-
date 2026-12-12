"""Provider-neutral normalized feed. Only use a source authorized for this purpose."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).parent
STATS=['total_kd','total_sig_landed','total_sig_atmp','total_td_success','total_td_atmp','total_sub_att','total_ctrl_seconds']
FIELDS=['fighter_id','fighter_name','dob','height_inches','reach_inches','stance']+STATS
REQUIRED=['fight_id','event_date','red_win','fight_stats_available','fight_duration_seconds','weight_class_clean']+[c+'_'+f for c in ['r','b'] for f in FIELDS]
def load_live(base):
    path=ROOT/'live_feed.json'
    if not path.exists(): return base.copy(), [], 'No authorized live feed configured.'
    payload=json.loads(path.read_text()); completed=payload['completed']; upcoming=payload['upcoming']
    if completed:
        new=pd.DataFrame(completed)
        if not set(REQUIRED)<=set(new): raise ValueError('Missing completed fight fields')
        new['event_date']=pd.to_datetime(new.event_date,errors='raise')
        if new.fight_id.isna().any() or not new.fight_id.is_unique or set(new.fight_id)&set(base.fight_id): raise ValueError('Duplicate or missing fight IDs')
        if not new.event_date.gt(base.event_date.max()).all() or new.event_date.gt(pd.Timestamp.utcnow().tz_localize(None).normalize()).any(): raise ValueError('Completed dates outside update window')
        if not new.red_win.dropna().isin([0,1]).all() or not new.fight_stats_available.isin([0,1]).all(): raise ValueError('Invalid outcomes or availability')
        new['fight_duration_seconds']=pd.to_numeric(new.fight_duration_seconds,errors='raise')
        if new.fight_duration_seconds.le(0).any(): raise ValueError('Nonpositive fight duration')
        known=set(base.r_fighter_id)|set(base.b_fighter_id)
        for c in ['r','b']:
            if not new[c+'_fighter_id'].isin(known).all(): raise ValueError('Unmapped fighter ID; review manually')
            for f in STATS:
                x=pd.to_numeric(new[c+'_'+f],errors='raise'); new[c+'_'+f]=x
                if x.lt(0).any(): raise ValueError('Negative statistics')
            for landed,attempted in [('total_sig_landed','total_sig_atmp'),('total_td_success','total_td_atmp')]:
                if new[c+'_'+landed].gt(new[c+'_'+attempted]).any(): raise ValueError('Invalid landed/attempted totals')
        if new.r_fighter_id.eq(new.b_fighter_id).any(): raise ValueError('Identical opponents')
        base=pd.concat([base,new],ignore_index=True)
    for fight in upcoming:
        if not {'event','date','red_id','blue_id','red_name','blue_name','weight','title','corner_confirmed'}<=fight.keys(): raise ValueError('Missing upcoming fields')
        pd.Timestamp(fight['date'])
        if type(fight['title']) is not bool or type(fight['corner_confirmed']) is not bool: raise ValueError('Invalid flags')
    return base,upcoming,'Feed updated: '+str(payload['updated_at'])
