import unittest,dataclasses,copy,statistics
from scipy.stats import false_discovery_control
from sinergia.local_numeric import mean_sd,adjusted_bh,rmse_compare
from sinergia.experiment_schema import synthetic
from sinergia.interaction_model import replication_suite,verify_replications,digest,analyze
class ReplicationR2(unittest.TestCase):
    def test_numerical_oracle(self):
        ps=[.04,.01,.2,.01,1]
        self.assertEqual(mean_sd([1,2,3]),(2,1))
        for x,y in zip(adjusted_bh(ps),false_discovery_control(ps)):self.assertAlmostEqual(x,y)
        self.assertEqual(rmse_compare([0,2],{"a":[0,2],"b":[2,0]})["rmse"],{"a":0,"b":2})
    def test_seed_fixed_replay(self):
        s=synthetic(interaction=3,n=64);r=replication_suite(s,[8,9,10])
        self.assertEqual(r,replication_suite(s,[8,9,10]));self.assertTrue(verify_replications(s,r))
        self.assertEqual(r["planned_seeds"],[8,9,10]);self.assertEqual(len(set(x["study_sha"] for x in r["rows"])),3)
        self.assertEqual(r["summary"]["effect_mean"],statistics.mean(x["effect_AB"] for x in r["rows"]))
        self.assertEqual(r["summary"]["intervals_estimable"],3)
        self.assertFalse(r["pooled_inference"]);self.assertFalse(r["external_generalization"])
    def test_invalid_seeds(self):
        s=synthetic()
        for seeds in ([1],[1,1],[1,7],[True,9],[8,2**32],list(range(8,59))):
            with self.assertRaises(ValueError):replication_suite(s,seeds)
    def test_unverified_recipe(self):
        s=dataclasses.replace(synthetic(),generation=())
        with self.assertRaises(ValueError):replication_suite(s,[8,9])
    def test_zero_noise_hold(self):
        r=replication_suite(synthetic(noise=0,interaction=3),[8,9,10])
        self.assertEqual(r["summary"]["intervals_estimable"],0)
        self.assertEqual(r["summary"]["intervals_covering_injected_effect"],0)
        self.assertEqual(r["summary"]["classification_counts"],{"sem inferência":3})
    def test_missing_explicit(self):
        s=synthetic(n=64,missing=True)
        with self.assertRaises(ValueError):replication_suite(s,[8,9])
        r=replication_suite(s,[8,9],True);self.assertTrue(r["allow_incomplete"]);self.assertTrue(verify_replications(s,r))
    def test_resealed_tamper(self):
        s=synthetic();r=replication_suite(s,[8,9]);z=copy.deepcopy(r);z["summary"]["effect_mean"]+=1
        z["receipt_sha"]=digest({k:v for k,v in z.items() if k!="receipt_sha"})
        self.assertFalse(verify_replications(s,z));self.assertFalse(verify_replications(synthetic(seed=12),r))
if __name__=="__main__":unittest.main()
