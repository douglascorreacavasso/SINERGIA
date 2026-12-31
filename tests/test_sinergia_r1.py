import unittest,dataclasses,copy,json,statistics,math,tempfile,pathlib
from scipy.stats import t
from sinergia.experiment_schema import synthetic,validate,verify_recipe,from_payload
from sinergia.interaction_model import analyze,split_plan,paired_gain,verify_analysis,digest
from sinergia.report import save_report,save_effects
class R1(unittest.TestCase):
 def test_immutable_rows_and_payload(self):
    s=synthetic();sha=s.sha()
    with self.assertRaises(TypeError):s.rows[0]['value']=99
    p=s.payload();p['rows'][0]['value']=99;self.assertEqual(s.sha(),sha);self.assertTrue(verify_recipe(s))
 def test_planned_all_missing_block(self):
    s=synthetic();b=s.planned_blocks[0];z=dataclasses.replace(s,rows=tuple(r for r in s.rows if r['block']!=b))
    self.assertRaises(ValueError,analyze,z)
    r=analyze(z,True);self.assertEqual(r['missing_planned_observations'],4);self.assertEqual(r['excluded_observations'],0);self.assertEqual(r['complete_blocks'],31);self.assertIn({'block':b,'missing':['00','10','01','11']},r['exclusions'])
    self.assertFalse(r['recipe_verified']);self.assertIsNone(r['effects']['AB']['p'])
 def test_no_planned_inventory_denied(self):
    s=synthetic();self.assertRaises(ValueError,validate,dataclasses.replace(s,planned_blocks=()))
    d=s.payload();d.pop('planned_blocks');self.assertRaises(ValueError,from_payload,d)
 def test_unplanned_observation_denied(self):
    s=synthetic();rows=list(s.rows);rows[0]={**rows[0],'block':'extra','sample_id':'extra:00'}
    self.assertRaises(ValueError,validate,dataclasses.replace(s,rows=tuple(rows)))
 def test_exclusion_flag_must_be_boolean(self):
    self.assertRaises(ValueError,analyze,synthetic(missing=True),'yes')
 def test_split_fixed_before_missingness(self):
    a=synthetic(n=64);b=synthetic(n=64,missing=True);ra=analyze(a)['holdout'];rb=analyze(b,True)['holdout']
    self.assertEqual(ra['split_sha256'],rb['split_sha256']);self.assertEqual(ra['planned_test_blocks'],rb['planned_test_blocks']);self.assertFalse(set(rb['training_blocks'])&set(rb['test_blocks']))
    self.assertEqual(set(rb['excluded_training_blocks']+rb['excluded_test_blocks']),{b.planned_blocks[-1]})
 def test_empty_holdout_no_resplit(self):
    s=synthetic(n=64);train,hold=split_plan(s);z=dataclasses.replace(s,rows=tuple(r for r in s.rows if r['block'] in train))
    r=analyze(z,True)['holdout'];self.assertEqual(r['test_blocks'],[]);self.assertEqual(r['excluded_test_blocks'],hold);self.assertEqual(r['comparison']['rmse'],{});self.assertEqual(r['paired_gain']['status'],'hold_no_reserved_observations')
 def test_holdout_perturbation_does_not_fit(self):
    s=synthetic(n=64);train,hold=split_plan(s);r=analyze(s)
    z=dataclasses.replace(s,rows=tuple({**x,'value':x['value']+3} if x['block'] in hold and x['cell']=='11' else x for x in s.rows))
    q=analyze(z);self.assertEqual(r['holdout']['interaction_estimated_train'],q['holdout']['interaction_estimated_train']);self.assertEqual(r['holdout']['split_sha256'],q['holdout']['split_sha256']);self.assertEqual(q['holdout']['paired_gain']['status'],'hold_descriptive');self.assertIsNone(q['effects']['AB']['p'])
 def test_content_duplicate_cross_split(self):
    s=synthetic(n=64);train,hold=split_plan(s);values={x['cell']:x['value'] for x in s.rows if x['block']==train[0]}
    z=dataclasses.replace(s,rows=tuple({**x,'value':values[x['cell']]} if x['block']==hold[0] else x for x in s.rows));q=analyze(z)
    self.assertTrue(any(set(x)=={train[0],hold[0]} for x in q['duplicate_block_vectors']));self.assertFalse(q['independence_supported_by_synthetic_recipe'])
    self.assertIsNone(q['effects']['AB']['p']);self.assertIsNone(q['holdout']['paired_gain']['ci_conditional_95'])
 def test_deterministic_noise_zero_no_false_inference(self):
    r=analyze(synthetic(interaction=3,n=64,noise=0))
    self.assertAlmostEqual(r['effects']['AB']['effect'],3);self.assertTrue(all(x['p'] is None for x in r['effects'].values()));self.assertIsNone(r['holdout']['paired_gain']['ci_conditional_95'])
 def test_gain_pair_exact_and_interval(self):
    y=[0]*10;a=[2+i*.1 for i in range(10)];b=[1+i*.1 for i in range(10)];d=[x*x-z*z for x,z in zip(a,b)]
    r=paired_gain(y,a,b);self.assertEqual(r['wins'],10);self.assertEqual(r['status'],'conditional_interval_improvement');self.assertAlmostEqual(r['mean_squared_error_reduction'],statistics.mean(d));se=statistics.stdev(d)/math.sqrt(10);self.assertAlmostEqual(r['ci_conditional_95'][0],statistics.mean(d)-t.ppf(.975,9)*se)
    q=paired_gain(y,b,a);self.assertEqual(q['status'],'conditional_interval_worse');self.assertEqual(q['losses'],10)
 def test_gain_small_ties_no_interval(self):
    for r in (paired_gain([0,0],[2,3],[1,1]),paired_gain([0]*10,[1]*10,[1]*10)):
      self.assertEqual(r['status'],'hold_descriptive');self.assertIsNone(r['ci_conditional_95'])
    self.assertEqual(paired_gain([0]*10,[1]*10,[1]*10)['ties'],10)
 def test_gain_misaligned_refused(self):self.assertRaises(ValueError,paired_gain,[0,1],[0],[1,2])
 def test_gain_not_equivalence_or_causation(self):
    r=analyze(synthetic(interaction=-3,n=100))
    self.assertIn('not necessarily benefit',r['baseline']['interpretation_scope']);self.assertIn('not causal',r['holdout']['paired_gain']['scope'])
 def test_receipt_and_rehashed_tamper(self):
    s=synthetic();r=analyze(s);self.assertTrue(verify_analysis(s,r));a=copy.deepcopy(r);a['effects']['AB']['effect']=99;a['analysis_sha256']=digest({k:v for k,v in a.items() if k!='analysis_sha256'})
    self.assertFalse(verify_analysis(s,a));self.assertFalse(verify_analysis(synthetic(seed=9),r))
 def test_export_exclusive_and_provenance(self):
    r=analyze(synthetic())
    with tempfile.TemporaryDirectory() as d:
      p=pathlib.Path(d)/'r.json';save_report(r,p);self.assertRaises(FileExistsError,save_report,r,p)
      q=pathlib.Path(d)/'r.csv';save_effects(r,q);self.assertIn('analysis_sha256',q.read_text(encoding='utf-8-sig').splitlines()[0]);self.assertRaises(FileExistsError,save_effects,r,q)
if __name__=='__main__':unittest.main(verbosity=2)
