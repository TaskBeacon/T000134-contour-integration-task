"""Task-specific item/interval preplan and denominator-preserving outcomes."""
import random

def make_schedule(settings):
    sid = str(settings.subject_id)
    if len(sid) != 3 or not sid.isascii() or not sid.isdigit() or int(sid) < 101:
        raise ValueError('subject_id must be a three-digit code from 101 to 999')
    sid = int(sid)
    n = settings.exemplars_per_bend
    expected = (2, 1, 10) if settings.diagnostic else (20, 2, 50)
    if (n, settings.total_blocks, settings.trial_per_block) != expected or type(n) is not int:
        raise ValueError('Use 2 x 50 research trials or 1 x 10 diagnostic trials')
    if sorted(settings.conditions) != [f'bend_{a}' for a in (15, 30, 45, 60, 75)] or settings.condition_weights is not None:
        raise ValueError('Use all five unique bends without weights')
    if settings.first_key == settings.second_key or sorted(settings.report_keys) != sorted([settings.first_key, settings.second_key]):
        raise ValueError('Report keys must match two distinct interval choices')
    rng=random.Random(int(settings.overall_seed)+sid);labels=[]
    for condition in settings.conditions:
        beta=int(condition.split('_')[1]);intervals=[1,2]*(n//2);rng.shuffle(intervals)
        labels.extend(f'b{beta}_{i:02d}|{target}' for i,target in enumerate(intervals))
    rng.shuffle(labels)
    if len(labels)!=settings.total_trials:raise ValueError('Plan count does not match total_trials')
    return labels

def decode(label):
    item,interval=label.split('|');beta=int(item.split('_')[0][1:])
    return dict(item_id=item,bend_deg=beta,bend_condition=f'bend_{beta}',target_interval=int(interval))

def score(response,rt,target,first='f',second='j'):
    chosen=1 if response==first else 2 if response==second else None
    return dict(chosen_interval=chosen,correct=chosen==target,missing_response=chosen is None,
                response_rt_s=rt if chosen is not None else None)

def summarize(rows):
    result=[]
    for beta in [15,30,45,60,75]:
        rr=[r for r in rows if r['bend_deg']==beta];valid=[r for r in rr if not r['missing_response']]
        correct=sum(bool(r['correct']) for r in rr)
        result.append(dict(bend_deg=beta,total=len(rr),valid=len(valid),missing=len(rr)-len(valid),correct=correct,
                      accuracy_all=correct/len(rr) if rr else None,accuracy_valid=correct/len(valid) if valid else None))
    return dict(conditions=result,physical_calibration=False,human_pilot=False,threshold_estimated=False)
