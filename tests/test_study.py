import unittest,dataclasses,math,tempfile,pathlib,json
from sinergia.experiment_schema import synthetic,validate,from_payload
from sinergia.baseline import contrast
from sinergia.interaction_model import analyze
from sinergia.stats import holm
from sinergia.report import save_report,save_effects
from sinergia.interaction_model import heureka_core
from sinergia.stats import metron_num,veredito_estat
from sinergia.local_numeric import mean_sd,adjusted_bh,rmse_compare
import numpy as np
from scipy.stats import ttest_1samp

class Tests(unittest.TestCase):
    def test_cells(self):self.assertEqual(len(synthetic().rows),128)
    def test_seed(self):self.assertEqual(synthetic(seed=10).sha(),synthetic(seed=10).sha())
    def test_different_seed(self):self.assertNotEqual(synthetic(seed=10).sha(),synthetic(seed=11).sha())
    def test_repeat(self):self.assertEqual(analyze(synthetic()),analyze(synthetic()))
    def test_positive(self):self.assertEqual(analyze(synthetic(interaction=4,n=100))['effects']['AB']['interpretation'],'positivo')
    def test_negative(self):self.assertEqual(analyze(synthetic(interaction=-4,n=100))['effects']['AB']['interpretation'],'negativo')
    def test_null(self):self.assertEqual(analyze(synthetic(a=0,b=0,interaction=0,n=100,seed=77))['effects']['AB']['interpretation'],'inconclusivo (não é equivalência)')
    def test_additive(self):
        r=analyze(synthetic(interaction=0,n=200));self.assertAlmostEqual(r['effects']['A']['effect'],3,delta=.25);self.assertAlmostEqual(r['effects']['B']['effect'],2,delta=.25);self.assertAlmostEqual(r['effects']['AB']['effect'],0,delta=.4)
    def test_mean_distinct_from_isolated(self):
        d=contrast({'00':10,'10':13,'01':12,'11':19});self.assertEqual((d['A'],d['B'],d['AB'],d['esperado_AB']),(5,4,4,15))
    def test_missing_default(self):
        with self.assertRaisesRegex(ValueError,'incompletos'):analyze(synthetic(missing=True))
    def test_missing_review(self):
        r=analyze(synthetic(missing=True),True);self.assertEqual(r['complete_blocks'],31);self.assertEqual(r['excluded_observations'],3);self.assertEqual(r['exclusions'][0]['missing'],['11'])
    def invalid(self,**fields):
        s=synthetic();rows=list(s.rows);rows[0]={**rows[0],**fields};return dataclasses.replace(s,rows=tuple(rows))
    def test_units(self):
        with self.assertRaisesRegex(ValueError,'unidade'):validate(self.invalid(unit='s'))
    def test_unknown_unit(self):
        with self.assertRaises(ValueError):analyze(synthetic(unit='inventada'))
    def test_duplicate_id(self):
        s=synthetic();rows=list(s.rows);rows[1]={**rows[1],'sample_id':rows[0]['sample_id']}
        with self.assertRaises(ValueError):validate(dataclasses.replace(s,rows=tuple(rows)))
    def test_duplicate_cell(self):
        with self.assertRaises(ValueError):validate(self.invalid(cell='10'))
    def test_nan(self):
        with self.assertRaises(ValueError):validate(self.invalid(value=float('nan')))
    def test_bool(self):
        with self.assertRaises(ValueError):validate(self.invalid(value=True))
    def test_real_source(self):
        with self.assertRaises(ValueError):validate(dataclasses.replace(synthetic(),source='real'))
    def test_duplicate_factor(self):
        with self.assertRaises(ValueError):analyze(synthetic(factor_a='a',factor_b='A'))
    def test_minimum(self):
        with self.assertRaises(ValueError):analyze(synthetic(n=8,missing=True),True)
    def test_holdout(self):
        r=analyze(synthetic(interaction=5,n=100))['holdout'];self.assertFalse(set(r['training_blocks'])&set(r['test_blocks']));self.assertEqual(len(r['training_blocks'])+len(r['test_blocks']),100);self.assertLess(r['comparison']['rmse']['interacao_treino'],r['comparison']['rmse']['aditivo'])
    def test_holm(self):self.assertEqual(holm([.01,.04,.03]),[.03,.06,.06])
    def test_bh_backend(self):self.assertEqual((veredito_estat.p_ajustado_bh if veredito_estat else adjusted_bh)([.01,.04,.03]),[.03,.04,.04])
    def test_mean_sd_backend(self):self.assertEqual((metron_num.media([1,2,3]),metron_num.desvio_padrao([1,2,3])) if metron_num else mean_sd([1,2,3]),(2,1))
    def test_rmse_backend(self):self.assertEqual((heureka_core.compare if heureka_core else rmse_compare)([1,2],{'a':[1,2],'b':[2,3]})['ranking'],['a','b'])
    def test_no_variance_no_false_proof(self):
        s=synthetic();rows=[{**x,'value':{'00':0,'10':2,'01':3,'11':5}[x['cell']]} for x in s.rows];r=analyze(dataclasses.replace(s,rows=tuple(rows)));self.assertIsNone(r['effects']['AB']['p']);self.assertIsNone(r['effects']['A']['ci_simultaneous'])
    def test_independent_ols(self):
        s=synthetic(interaction=3,n=80);res=analyze(s)
        # Explicit 0/1 model with intercept, A, B, AB, independent of production contrast implementation.
        x=[];y=[]
        for row in s.rows:
            a,b=map(int,row['cell']);x.append([1,a,b,a*b]);y.append(row['value'])
        beta=np.linalg.lstsq(x,y,rcond=None)[0]
        want=[beta[1]+beta[3]/2,beta[2]+beta[3]/2,beta[3]]
        for k,w in zip(('A','B','AB'),want):self.assertAlmostEqual(res['effects'][k]['effect'],w,places=10)
    def test_independent_t(self):
        s=synthetic();r=analyze(s);blocks,_=validate(s);vals=[z['11']-z['01']-z['10']+z['00'] for z in blocks.values()]
        self.assertAlmostEqual(r['effects']['AB']['p'],float(ttest_1samp(vals,0).pvalue),places=11)
        lo,hi=r['effects']['AB']['ci_simultaneous'];self.assertLess(lo,r['effects']['AB']['effect']);self.assertGreater(hi,r['effects']['AB']['effect'])
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            r=analyze(synthetic());p=pathlib.Path(d);save_report(r,p/'r.json');save_effects(r,p/'r.csv')
            self.assertEqual(json.loads((p/'r.json').read_text(encoding='utf-8')),r);self.assertIn('p_holm',(p/'r.csv').read_text(encoding='utf-8-sig'))
    def test_roundtrip(self):
        s=synthetic();self.assertEqual(s.sha(),from_payload(json.loads(json.dumps(s.payload()))).sha())
