import json,statistics
from pathlib import Path
from sinergia.experiment_schema import synthetic
from sinergia.interaction_model import analyze
def main():
    summary={}
    for key,a,b,ab in [('nulo',0,0,0),('aditivo',3,2,0),('positivo',3,2,3),('negativo',3,2,-3)]:
        series=[]
        for seed in range(50):
            result=analyze(synthetic(a,b,ab,64,seed)); est=result['effects']['AB'];series.append({'seed':seed,'effect_AB':est['effect'],'holm':est['p_holm'],'ci':est['ci_simultaneous'],'classification':est['interpretation'],'holdout_rmse':result['holdout']['comparison']['rmse'],'sha':result['study_sha256']})
        summary[key]={'truth_AB':ab,'runs':len(series),'mean_estimate_AB':statistics.mean(x['effect_AB'] for x in series),'coverage_AB':sum(x['ci'][0]<=ab<=x['ci'][1] for x in series),'positive':sum(x['classification']=='positivo' for x in series),'negative':sum(x['classification']=='negativo' for x in series),'inconclusive':sum(x['classification'].startswith('inconclusivo') for x in series),'series':series}
    out=Path(__file__).resolve().parent/'evidencias';out.mkdir(exist_ok=True);(out/'QA-ESTUDOS.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:{x:y for x,y in v.items() if x!='series'} for k,v in summary.items()},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
