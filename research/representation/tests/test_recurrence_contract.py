import unittest
from archi_repe.recurrence_contract import plan, update_policy, validate_observation, summarize
from archi_repe.bdh_experiment import reference_update

W=((0,2),(2,4),(4,6))
class Reference:
    update=staticmethod(reference_update)

class RecurrenceTests(unittest.TestCase):
    def test_schedules(self):
        self.assertEqual(plan("C0",6,W).layers,tuple(range(6)))
        self.assertEqual(plan("C1",6,W).layers,(0,1,2,2,3,3,4,5))
        self.assertEqual(plan("C2",6,W).layers,(0,1,2,3,2,3,4,5))
        self.assertEqual(plan("C3",6,W,q=[1,.5,.5],z=[0,0,0]).layers,(0,1,0,1,2,3,4,5))
    def test_adaptive(self):
        self.assertEqual(len(plan("C4",6,W,score=.8,threshold=.7).layers),6)
        self.assertEqual(len(plan("C4",6,W,score=.6,threshold=.7).layers),8)
        self.assertEqual(plan("C5",6,W,q=[.2,.3,.8],z=[0,0,0],score=.6,threshold=.7).layers,(0,1,2,3,4,5,4,5))
        with self.assertRaises(ValueError): plan("C5",6,W,q=[.5]*3,z=[0]*3)
    def test_existing_reference_and_ablation(self):
        q,z=update_policy(Reference(),[.5]*3,[0]*3,"retain",False)
        self.assertEqual(q,[.375,.5,.5]); self.assertEqual(z,[-.0625,.015625,0])
        _,diag=update_policy(Reference(),[.5]*3,[0]*3,"retain",False,coupling="diagonal")
        self.assertEqual(diag,[-.0625,0,0])
        with self.assertRaises(ValueError): update_policy(Reference(),q,z,"retain",None)
    def test_receipt_rejects_fake_or_unsafe_execution(self):
        p=plan("C2",6,W)
        r=dict(cache_mode="disabled",actual_layers=list(p.layers),parameter_sha256_before="a"*64,parameter_sha256_after="a"*64,residual_l2=[1.]*8)
        self.assertTrue(validate_observation(p,r))
        for change in (dict(cache_mode="shared"),dict(actual_layers=list(range(6))),dict(parameter_sha256_after="b"*64),dict(residual_l2=[float("nan")]*8)):
            with self.assertRaises(ValueError): validate_observation(p,{**r,**change})
    def test_metrics(self):
        s=summarize([dict(correct=True,wall_seconds=2,probability=.8),dict(correct=False,wall_seconds=3,probability=.4)])
        self.assertEqual(s["wall_seconds_per_success"],5)
        self.assertIsNone(s["energy_joules"])
        self.assertAlmostEqual(s["brier"],.1)
        self.assertIsNone(summarize([dict(correct=False,wall_seconds=2)])["wall_seconds_per_success"])
    def test_windows(self):
        for w in (((0,2),(2,3),(4,6)),((0,2),(0,2),(4,6)),((0,2),(2,4),(4,7))):
            with self.assertRaises(ValueError): plan("C2",6,w)
