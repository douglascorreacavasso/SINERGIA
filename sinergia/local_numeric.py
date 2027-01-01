"""Independent local numeric helpers, not redistributions of external engines."""
import math,statistics
def mean_sd(xs):
    if len(xs)<2:raise ValueError("At least two values")
    return statistics.mean(xs),statistics.stdev(xs)
def adjusted_bh(ps):
    if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in ps):raise ValueError("Invalid p-values")
    m=len(ps);q=[0.0]*m;minimum=1.0
    for rank,i in reversed(list(enumerate(sorted(range(m),key=lambda i:ps[i]),1))):
        minimum=min(minimum,ps[i]*m/rank);q[i]=minimum
    return q
def rmse_compare(y,predictions):
    if not y or any(len(v)!=len(y) for v in predictions.values()):raise ValueError("Predictions must align")
    if not all(type(x) in (int,float) and math.isfinite(x) for x in [*y,*(x for vs in predictions.values() for x in vs)]):raise ValueError("Nonfinite predictions")
    scores={name:math.sqrt(statistics.mean((p-q)**2 for p,q in zip(y,values))) for name,values in predictions.items()}
    return {"n":len(y),"rmse":scores,"ranking":sorted(scores,key=lambda k:(scores[k],k)),"status":"local_rmse_descriptive"}
