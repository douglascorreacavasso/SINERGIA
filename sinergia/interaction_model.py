'''Synthetic factorial analysis; fixed planned split, conditional paired evaluation.'''
import random,statistics,math,hashlib,json
from scipy.stats import t
from .experiment_schema import validate,verify_recipe,CELLS,synthetic
from .baseline import contrast
from .stats import infer,stats_backend
from .local_numeric import rmse_compare
try:
    from .vendor import heureka_core
except ModuleNotFoundError as exc:
    if exc.name not in ("sinergia.vendor","sinergia.vendor.heureka_core"):raise
    heureka_core=None
def numerical_backend():return {"statistics":stats_backend(),"comparison":"vendor" if heureka_core is not None else "local_rmse"}

MIN_HOLDOUT_INTERVAL=8
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def split_plan(study):
    ids=sorted(study.planned_blocks);random.Random(study.seed^0xDAB).shuffle(ids)
    return ids[:len(ids)*3//4],ids[len(ids)*3//4:]
def paired_gain(y,a,b,eligible=True):
    if not (len(y)==len(a)==len(b)) or not all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e13 for v in [*y,*a,*b]):raise ValueError("Perdas pareadas exigem valores finitos e alinhados")
    la=[(q-x)**2 for q,x in zip(y,a)];lb=[(q-z)**2 for q,z in zip(y,b)];d=[x-z for x,z in zip(la,lb)]
    if not d:return {'status':'hold_no_reserved_observations','n':0,'mean_squared_error_reduction':None,'ci_conditional_95':None,'wins':0,'ties':0,'losses':0}
    scale=max(1.,*la,*lb,*[abs(x) for x in d]);floor=32*math.ulp(scale)
    mu=statistics.mean(d);sd=statistics.stdev(d) if len(d)>1 else None
    out={'status':'hold_descriptive','n':len(d),'mean_squared_error_reduction':mu,'sd_paired':sd,'se_paired':None,'ci_conditional_95':None,'wins':sum(x>floor for x in d),'ties':sum(abs(x)<=floor for x in d),'losses':sum(x< -floor for x in d),'numeric_sd_floor':floor,'reason':'Small training/holdout, unverified independence or numerically constant loss differences; descriptive only.','scope':'Paired squared error reduction, conditional on fixed training estimate; approximate t interval assumes independent roughly normal paired loss differences; excludes training uncertainty, not causal or physical benefit.'}
    if eligible and len(d)>=MIN_HOLDOUT_INTERVAL and sd is not None and sd>floor:
        se=sd/math.sqrt(len(d));crit=float(t.ppf(.975,len(d)-1));lo,hi=mu-crit*se,mu+crit*se
        out.update(status='conditional_interval_improvement' if lo>0 else 'conditional_interval_worse' if hi<0 else 'inconclusive',se_paired=se,ci_conditional_95=[lo,hi],reason='Descriptive conditional paired interval under explicit synthetic assumptions; no selection or transfer.')
    return out
def analyze(study,allow_incomplete=False):
    blocks,exclusions=validate(study,allow_incomplete)
    planned_train,planned_hold=split_plan(study);train=[i for i in planned_train if i in blocks];hold=[i for i in planned_hold if i in blocks]
    ids=sorted(blocks);cv=[contrast(blocks[i]) for i in ids]
    content={}
    for i in ids:content.setdefault(digest([0.0 if blocks[i][c]==0 else blocks[i][c] for c in CELLS]),[]).append(i)
    duplicates=[v for v in content.values() if len(v)>1]
    recipe_ok=verify_recipe(study);independent=recipe_ok and not duplicates
    floor=32*math.ulp(max(1.,*[abs(v) for b in blocks.values() for v in b.values()]))
    effects=infer(cv,numeric_floor=floor,independent_supported=independent)
    tr=[contrast(blocks[i])['AB'] for i in train];full_delta=statistics.mean(tr) if tr else None
    y=[blocks[i]['11'] for i in hold];additive=[contrast(blocks[i])['esperado_AB'] for i in hold]
    improved=[x+full_delta for x in additive] if full_delta is not None else []
    comparison=(heureka_core.compare if heureka_core is not None else rmse_compare)(y,{'aditivo':additive,'interacao_treino':improved}) if y and tr else {'n':0,'rmse':{},'ranking':[],'status':'hold_no_train_or_test'}
    gain=paired_gain(y,additive,improved,independent and len(train)>=8) if y and tr else paired_gain([],[],[],False)
    gain['unit']=study.unit+'²';gain['rmse_reduction']=comparison['rmse'].get('aditivo',0)-comparison['rmse'].get('interacao_treino',0) if comparison['rmse'] else None
    train_sd=statistics.stdev(tr) if len(tr)>1 else None
    r={'schema':'sinergia.study.v2','study_id':study.study_id,'source':'synthetic','study_sha256':study.sha(),'unit':study.unit,'factor_a':study.factor_a,'factor_b':study.factor_b,'hypothesis':study.hypothesis,'seed':study.seed,
    'recipe_verified':recipe_ok,'generation_recipe':dict(study.generation) if recipe_ok else None,'analysis_request':{'allow_incomplete':allow_incomplete},'independence_supported_by_synthetic_recipe':independent,'duplicate_block_vectors':duplicates,'numeric_sd_floor':floor,
    'planned_blocks':len(study.planned_blocks),'planned_observations':len(study.planned_blocks)*4,'n_observations':len(study.rows),'missing_planned_observations':len(study.planned_blocks)*4-len(study.rows),'complete_blocks':len(blocks),'included_observations':len(blocks)*4,'excluded_observations':len(study.rows)-len(blocks)*4,'exclusions':exclusions,
    'cell_means':{k:statistics.mean(v[k] for v in blocks.values()) for k in CELLS},
    'effects':effects,'baseline':{'expected_mean_AB':statistics.mean(z['esperado_AB'] for z in cv),'observed_mean_AB':statistics.mean(z['observado_AB'] for z in cv),'isolated_A':statistics.mean(z['A_isolado'] for z in cv),'isolated_B':statistics.mean(z['B_isolado'] for z in cv),'interpretation_scope':'positive/negative additive interaction is not necessarily benefit or harm'},
    'holdout':{'planned_training_blocks':planned_train,'planned_test_blocks':planned_hold,'training_blocks':train,'test_blocks':hold,'excluded_training_blocks':[i for i in planned_train if i not in blocks],'excluded_test_blocks':[i for i in planned_hold if i not in blocks],'split_sha256':digest([planned_train,planned_hold]),'interaction_estimated_train':full_delta,'training_interaction_sd':train_sd,'training_interaction_se':train_sd/math.sqrt(len(tr)) if train_sd is not None else None,'comparison':comparison,'paired_gain':gain,'scope':'Predicao condicional usando 00/10/01 reservadas; split planejado antes de excluir blocos, sem resplit. Inferencia dos contrastes usa todos os completos predefinidos, ranking nao altera modelo.'},
    'method':'contrastes ao nivel do bloco; t bicaudal df=n-1, Holm FWER 0.05, CI Bonferroni simultaneo 95%, BH apenas exploratorio; paired loss interval separate exploratory conditional assessment','limitations':['Somente dados sinteticos; sem experimento externo.', 'Inferencia t pressupoe blocos independentes e contrastes aproximadamente normais; nao testa equivalencia, causalidade ou beneficio.', 'Escala aditiva declarada; sem conversoes implicitas.', 'Exclusao explicita de blocos incompletos nao prova missingness aleatoria; efeito condicionado aos completos.','Ganho holdout condicional a estimativa de treino fixa; intervalo nao inclui incerteza de treino.']}
    backend=numerical_backend()
    if any(v!='vendor' for v in backend.values()):r['numeric_backend']=backend
    r['analysis_sha256']=digest(r);return r
def validate_result(r):
    if not isinstance(r,dict) or r.get('schema')!='sinergia.study.v2' or r.get('analysis_sha256')!=digest({k:v for k,v in r.items() if k!='analysis_sha256'}):raise ValueError('Recibo de analise divergente')
    return True
def verify_analysis(study,r):
    try:
        validate_result(r);return study.sha()==r['study_sha256'] and analyze(study,r['analysis_request']['allow_incomplete'])==r
    except (ValueError,KeyError,TypeError,OverflowError):return False


def replication_suite(study,seeds,allow_incomplete=False):
    """Replay a fixed synthetic recipe at explicitly different seeded runs."""
    validate(study,allow_incomplete)
    if not verify_recipe(study):raise ValueError("Receita sintética não verificada")
    if type(seeds) not in (list,tuple) or not 2<=len(seeds)<=50 or any(type(s) is not int or not 0<=s<=2**32-1 for s in seeds) or len(set(seeds))!=len(seeds) or study.seed in seeds:
        raise ValueError("Informe 2–50 sementes únicas, diferentes da original")
    g=dict(study.generation)
    if len(seeds)*g["n"]*4>200000:raise ValueError("Limite de 200.000 observações sintéticas por lote")
    rows=[]
    for seed in seeds:
        r=analyze(synthetic(**{**g,"seed":seed}),allow_incomplete)
        e=r["effects"]["AB"];gain=r["holdout"]["paired_gain"]
        rows.append({"seed":seed,"study_sha":r["study_sha256"],"analysis_sha":r["analysis_sha256"],"effect_AB":e["effect"],"p_holm":e["p_holm"],"ci_simultaneous":e["ci_simultaneous"],"classification":e["interpretation"],"gain_state":gain["status"],"gain_MSE":gain["mean_squared_error_reduction"]})
    observed=[r["effect_AB"] for r in rows];ci=[r["ci_simultaneous"] for r in rows if r["ci_simultaneous"] is not None]
    truth=g["interaction"];classes={}
    for r in rows:classes[r["classification"]]=classes.get(r["classification"],0)+1
    body={"schema":"sinergia.synthetic-replications/1","reference_study_sha":study.sha(),"reference_seed":study.seed,"planned_seeds":list(seeds),"allow_incomplete":allow_incomplete,"recipe_without_seed":{k:v for k,v in g.items() if k!="seed"},"numeric_backend":numerical_backend(),"rows":rows,"summary":{"runs":len(rows),"effect_mean":statistics.mean(observed),"effect_min":min(observed),"effect_max":max(observed),"classification_counts":classes,"intervals_estimable":len(ci),"intervals_covering_injected_effect":sum(x[0]<=truth<=x[1] for x in ci),"injected_effect":truth},"synthetic":True,"pooled_inference":False,"external_generalization":False,"scope":"Descriptive repeated same-generator PRNG seeds; finite sampled interval coverage only, no validation of general power or empirical causal conclusions."}
    return {**body,"receipt_sha":digest(body)}
def verify_replications(study,result):
    try:
        return type(result) is dict and result==replication_suite(study,result["planned_seeds"],result["allow_incomplete"])
    except (ValueError,TypeError,KeyError,OverflowError):return False
