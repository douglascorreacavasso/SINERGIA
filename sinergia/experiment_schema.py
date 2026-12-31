"""Contrato estrito para dados exclusivamente sintéticos de quatro células por bloco."""
from dataclasses import dataclass
from types import MappingProxyType
from collections.abc import Mapping
import json,hashlib,math,random,re
CELLS=('00','10','01','11')
UNITS=('pontos','ms','s','unidades','%')
@dataclass(frozen=True)
class Study:
    study_id:str; factor_a:str; factor_b:str; unit:str; seed:int
    rows:tuple; source:str='synthetic'
    hypothesis:str='Interação aditiva em escala declarada'
    planned_blocks:tuple=()
    generation:tuple=()
    def __post_init__(self):
        if type(self.rows) is not tuple or not all(isinstance(r,Mapping) for r in self.rows):raise ValueError('Linhas imutaveis exigidas')
        object.__setattr__(self,'rows',tuple(MappingProxyType(dict(r)) for r in self.rows))
        if type(self.planned_blocks) is not tuple or type(self.generation) is not tuple:raise ValueError('Inventario/receita imutaveis exigidos')
    def payload(self): return {'study_id':self.study_id,'factor_a':self.factor_a,'factor_b':self.factor_b,'unit':self.unit,'seed':self.seed,'rows':tuple(dict(r) for r in self.rows),'source':self.source,'hypothesis':self.hypothesis,'planned_blocks':self.planned_blocks,'generation':self.generation}
    def sha(self):
        return hashlib.sha256(json.dumps(self.payload(),ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()
def validate(study,allow_incomplete=False):
    if not isinstance(study,Study) or study.source!='synthetic': raise ValueError('Somente estudo sintético')
    if type(allow_incomplete) is not bool:raise ValueError('Exclusao exige decisao booleana explicita')
    if study.unit not in UNITS or not all(isinstance(x,str) and 1<=len(x.strip())<=80 and not any(ord(c)<32 for c in x) for x in (study.factor_a,study.factor_b)) or study.factor_a.strip().casefold()==study.factor_b.strip().casefold(): raise ValueError('Unidade/fatores inválidos')
    if type(study.seed)!=int or not 0<=study.seed<=2**32-1 or not all(isinstance(x,str) and 1<=len(x.strip())<=200 and not any(ord(c)<32 for c in x) for x in (study.study_id,study.hypothesis)): raise ValueError('Protocolo ausente')
    if len(study.rows)>40000: raise ValueError('Limite de 40.000 observações')
    planned=study.planned_blocks
    if not 8<=len(planned)<=10000 or not all(isinstance(b,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,60}',b) for b in planned) or len(set(planned))!=len(planned):raise ValueError('Inventario planejado ausente, duplicado ou invalido')
    blocks={b:{} for b in planned}; ids=set()
    for row in study.rows:
        if set(row)!={'sample_id','block','cell','value','unit'}: raise ValueError('Campos inválidos')
        sid,b,c,v,u=(row[k] for k in ('sample_id','block','cell','value','unit'))
        if not isinstance(sid,str) or not sid or sid in ids or not isinstance(b,str) or b not in blocks or sid!=f'{b}:{c}': raise ValueError('Unidade experimental repetida ou ID inválido')
        if c not in CELLS or u!=study.unit: raise ValueError('Combinação/unidade incompatível')
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e12: raise ValueError('Leitura não finita/fora da faixa')
        ids.add(sid); cell=blocks[b]
        if c in cell: raise ValueError('Célula duplicada no bloco')
        cell[c]=float(v)
    complete={k:v for k,v in sorted(blocks.items()) if set(v)==set(CELLS)}
    exclusions=[{'block':k,'missing':[c for c in CELLS if c not in v]} for k,v in sorted(blocks.items()) if k not in complete]
    if exclusions and not allow_incomplete: raise ValueError('Blocos incompletos: revisar exclusões; não preencher com zero')
    if len(complete)<8: raise ValueError('Mínimo de 8 blocos completos para análise e holdout')
    return complete,exclusions
def synthetic(a=3,b=2,interaction=0,n=32,seed=7,noise=1.0,unit='pontos',factor_a='A',factor_b='B',missing=False):
    if type(missing) is not bool or type(n)!=int or not 8<=n<=10000 or type(seed)!=int or not 0<=seed<=2**32-1: raise ValueError('Quantidade/semente inválida')
    if any(type(x) not in (float,int) or not math.isfinite(x) or abs(x)>1e8 for x in (a,b,interaction,noise)) or noise<0: raise ValueError('Parâmetros sintéticos inválidos')
    rng=random.Random(seed); rows=[]
    for i in range(n):
        block=f'B{i:05d}'; base=10+rng.gauss(0,2)
        for cell in CELLS:
            if missing and i==n-1 and cell=='11': continue
            ia,ib=map(int,cell)
            val=base+a*ia+b*ib+interaction*ia*ib+rng.gauss(0,noise)
            rows.append(dict(sample_id=f'{block}:{cell}',block=block,cell=cell,value=val,unit=unit))
    generation=(('a',a),('b',b),('interaction',interaction),('n',n),('seed',seed),('noise',noise),('unit',unit),('factor_a',factor_a),('factor_b',factor_b),('missing',missing))
    return Study(f'sintetico-{seed}',factor_a,factor_b,unit,seed,tuple(rows),planned_blocks=tuple(f'B{i:05d}' for i in range(n)),generation=generation)
def from_payload(p):
    if not isinstance(p,dict) or not set(p)<=set(Study.__dataclass_fields__) or not isinstance(p.get('rows'),(list,tuple)) or not isinstance(p.get('planned_blocks'),(list,tuple)):raise ValueError('Inventario planejado obrigatorio')
    return Study(**{**p,'rows':tuple(p['rows']),'planned_blocks':tuple(p['planned_blocks']),'generation':tuple(tuple(x) for x in p.get('generation',()))})
def verify_recipe(study):
    try:
        if len(study.generation)!=10 or any(type(x) is not tuple or len(x)!=2 for x in study.generation):return False
        g=dict(study.generation)
        return set(g)=={'a','b','interaction','n','seed','noise','unit','factor_a','factor_b','missing'} and synthetic(**g).sha()==study.sha()
    except (TypeError,ValueError,OverflowError):return False

