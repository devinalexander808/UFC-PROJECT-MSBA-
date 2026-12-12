import pandas as pd
import numpy as np

# Create historical snapshot function
def historical_snapshot(past, date):
    valid = past.loc[past.win.notna()]
    return {'prior_fights':len(past), 'prior_decisive':len(valid),
            'prior_wins':valid.win.sum(), 'prior_losses':len(valid)-valid.win.sum(),
            'prior_win_rate':valid.win.mean(),
            'days_since_last':(date-past.event_date.max()).days if len(past) else np.nan,
            'last_history_date':past.event_date.max() if len(past) else pd.NaT}

# Define recent performance features
def recent_snapshot(past):
    # Use the last five decisive fights; include all ties at the boundary.
    valid = past.loc[past.win.notna()]
    recent = valid if len(valid)<=5 else valid.loc[valid.event_date.ge(valid.event_date.iloc[-5])]
    # Same-day mixed outcomes have unknown order: stop the streak at that date.
    streak = 0
    for _, day in reversed(list(past.groupby('event_date',sort=True))):
        if not day.win.eq(1).all(): break
        streak += len(day)
    return {'recent_win_rate':recent.win.mean(), 'win_streak':streak}

# Define striking features
def ratio(a,b):
    return a/b if pd.notna(b) and b>0 else np.nan

def striking_snapshot(past):
    return {'prior_strike_accuracy':ratio(past.total_sig_landed.sum(min_count=1),past.total_sig_atmp.sum(min_count=1)),
            'prior_sig_landed_avg':past.total_sig_landed.mean(),
            'prior_kd_avg':past.total_kd.mean()}

# Define grappling features
def grappling_snapshot(past):
    return {'prior_td_accuracy':ratio(past.total_td_success.sum(min_count=1),past.total_td_atmp.sum(min_count=1)),
            'prior_td_avg':past.total_td_success.mean(),
            'prior_sub_avg':past.total_sub_att.mean(),
            'prior_ctrl_avg':past.total_ctrl_seconds.mean(),
            'prior_stats_fights':past.fight_stats_available.eq(1).sum()}