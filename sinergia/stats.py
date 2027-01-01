"""Inferência por contrastes em blocos independentes; não garantia de causalidade."""
import math
from scipy.stats import t
from .local_numeric import mean_sd,adjusted_bh
try:
    from .vendor import metron_num,veredito_estat
except ModuleNotFoundError as exc:
    if exc.name not in ("sinergia.vendor","sinergia.vendor.metron_num","sinergia.vendor.veredito_estat"):raise
    metron_num=veredito_estat=None
def stats_backend():return "vendor" if metron_num is not None and veredito_estat is not None else "local_statistics_bh"

def holm(ps):
    order=sorted(range(len(ps)),key=lambda i:ps[i]); out=[0.]*len(ps); maximum=0.
    for rank,i in enumerate(order):
        maximum=max(maximum,min(1.,ps[i]*(len(ps)-rank))); out[i]=maximum
    return out
def estimate(xs,alpha=.05,m=3,numeric_floor=0.):
    n=len(xs); mean,sd=(metron_num.media(xs),metron_num.desvio_padrao(xs)) if metron_num is not None else mean_sd(xs); se=sd/math.sqrt(n)
    crit=float(t.ppf(1-alpha/(2*m),n-1))
    if sd<=numeric_floor or se==0:
        p=None; status='variancia_zero_sem_inferencia' if se==0 else 'variancia_numerica_sem_inferencia'
        # Exact arithmetic in generated samples is descriptive only; no fabricated p.
        ci=None
    else:
        p=float(2*t.sf(abs(mean/se),n-1)); ci=[mean-crit*se,mean+crit*se];status='estimado'
    return {'n':n,'effect':mean,'sd':sd,'se':se,'ci_simultaneous':ci,'p':p,'p_numeric_underflow':p==0 if p is not None else False,'status':status,'numeric_sd_floor':numeric_floor}
def infer(contrasts,numeric_floor=0.,independent_supported=True):
    results={k:estimate([r[k] for r in contrasts],numeric_floor=numeric_floor) for k in ('A','B','AB')}
    if not independent_supported:
        for r in results.values():r.update(p=None,p_numeric_underflow=False,ci_simultaneous=None,status="proveniencia_ou_duplicacao_sem_inferencia")
    valid=[k for k,r in results.items() if r['p'] is not None]
    # Reserve all three hypotheses including non-estimable ones as p=1, keeping family fixed.
    allp=[results[k]['p'] if k in valid else 1. for k in results]
    h=holm(allp); bh=veredito_estat.p_ajustado_bh(allp) if veredito_estat is not None else adjusted_bh(allp)
    for i,(k,r) in enumerate(results.items()):
        r['p_holm']=h[i] if k in valid else None; r['q_bh_exploratory']=bh[i] if k in valid else None
        r['interpretation']=('sem inferência' if k not in valid else 'positivo' if h[i]<=.05 and r['effect']>0 else 'negativo' if h[i]<=.05 and r['effect']<0 else 'inconclusivo (não é equivalência)')
    return results
