import json,csv
from pathlib import Path
from .interaction_model import validate_result
def save_report(result,path):
    p=Path(path)
    if p.suffix.lower()!='.json': raise ValueError('Destino .json obrigatório')
    validate_result(result)
    with p.open('x',encoding='utf8') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def save_effects(result,path):
    p=Path(path)
    if p.suffix.lower()!='.csv':raise ValueError('Destino .csv obrigatório')
    validate_result(result)
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['effect','unit','mean','p','p_holm','ci_low','ci_high','n','state','p_numeric_underflow','study_sha256','analysis_sha256','recipe_verified','numeric_sd_floor'])
        for k,v in result['effects'].items():w.writerow([k,result['unit'],v['effect'],v['p'],v['p_holm'],*(v['ci_simultaneous'] or [None,None]),v['n'],v['status'],v['p_numeric_underflow'],result['study_sha256'],result['analysis_sha256'],result['recipe_verified'],v['numeric_sd_floor']])
