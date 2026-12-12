import html
import pandas as pd

def esc(x):
    return html.escape(str(x)) if pd.notna(x) else 'Unavailable'

def recent_fights(data, date, fid):
    past=data.loc[data.event_date.lt(date)&(data.r_fighter_id.eq(fid)|data.b_fighter_id.eq(fid))].sort_values(['event_date','fight_id'],ascending=False).head(5)
    result=[]
    for _,r in past.iterrows():
        red=r.r_fighter_id==fid
        outcome=r.get('red_win'); status=str(r.get('result_status','')).lower()
        if pd.notna(outcome) and outcome in (0,1): mark='W' if bool(outcome)==red else 'L'
        elif 'draw' in status: mark='D'
        elif status in ('nc','no contest','no_contest'): mark='NC'
        else: mark='?'
        round_=r.get('finish_round'); time=r.get('finish_time'); method=r.get('method')
        details=[esc(method)] if pd.notna(method) else []
        if pd.notna(round_): details.append('R'+esc(str(round_).removesuffix('.0')))
        if pd.notna(time): details.append(esc(time))
        result.append((mark,esc(r.get('b_fighter_name' if red else 'r_fighter_name')), ' · '.join(details) or 'Finish details unavailable',r.event_date.strftime('%b %d, %Y')))
    return result

def history_html(data,date,red,blue,rname,bname):
    cols=[]
    for fid,name,color in [(red,rname,'#ff6268'),(blue,bname,'#65a9ff')]:
        cards=[]
        for mark,opp,details,day in recent_fights(data,date,fid):
            bg={'W':'#166534','L':'#991b1b'}.get(mark,'#52525b')
            cards.append(f'<div class="fight-card"><div class="fight-line"><span class="fight-mark" style="background:{bg}">{mark}</span><div><strong>{opp}</strong><div class="fight-meta">{details}</div></div></div><div class="fight-date">{day}</div></div>')
        cols.append(f'<div><div class="fight-heading" style="color:{color}">{esc(name)}</div>'+(''.join(cards) or '<p>No recorded fights</p>')+'</div>')
    return '''<style>.fight-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}.fight-heading{font-weight:800;margin:0 0 10px}.fight-card{background:#1c1c25;border:1px solid #30303b;border-radius:10px;padding:12px;margin-bottom:8px;min-height:86px}.fight-line{display:flex;align-items:center;gap:10px}.fight-mark{border-radius:7px;min-width:30px;height:30px;display:grid;place-items:center;color:white;font-weight:800}.fight-meta,.fight-date{color:#b9bbc6;font-size:13px}.fight-date{margin-top:6px}@media(max-width:520px){.fight-grid{gap:6px}.fight-card{padding:8px}}</style><div class="fight-grid">'''+''.join(cols)+'</div>'
