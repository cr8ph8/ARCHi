import unittest
import numpy as np
from archi_repe.recirculation import FirstPass, Path, Q2EFeedback, norm_mix, step
from archi_repe.bdh_experiment import reference_update

class Fixture:
    """Synthetic cache fixture, NOT a transformer or Qwen model."""
    def __init__(self):
        self.cache = {}
        self.events = []
    def first_pass(self, token, position, path):
        self.events.append(("first", position))
        v = self.cache.get(position-1, 0)
        self.cache[position] = float(token + v)
        return FirstPass(np.array([token+v, -token-v]), np.array([3.,4.]), np.array([0.,2.]))
    def replay_upper(self, position, destination, residual):
        self.events.append(("replay", position))
        self.cache[position] += float(residual[1]-4)
        return np.array([self.cache[position], -self.cache[position]])

class Oracle:
    """Existing Python parity oracle; not native Swift execution."""
    def update(self, q, lane, useful):
        return reference_update(q,lane,useful)

class RecirculationTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(3,1,5,.15)
    def test_mix(self):
        np.testing.assert_allclose(norm_mix([3,4],[0,2],.15), [3,4.75])
    def test_convex(self):
        np.testing.assert_allclose(norm_mix([3,4],[0,2],.15,.85), [2.55,4.15])
    def test_zero_source(self):
        np.testing.assert_array_equal(norm_mix([3,4],[0,0],.15), [3,4])
    def test_ramp(self):
        p=Path(3,1,5,.15,ramp=10)
        self.assertEqual([p.coefficient(i) for i in (0,5,10,20)], [0,.075,.15,.15])
    def test_invalid(self):
        for d,s in [([1],[1,2]), ([np.nan],[1]), ([],[]), ([1],[np.inf])]:
            with self.assertRaises(ValueError): norm_mix(d,s,.15)
        with self.assertRaises(ValueError): Path(1,3,5,.15)
    def test_readout_and_dependency(self):
        a,b=Fixture(),Fixture()
        l0,_=step(a,1,0,self.path,"baseline")
        l1,r=step(b,1,0,self.path)
        np.testing.assert_array_equal(l0,l1)
        self.assertEqual(r["readout"],"first")
        l0,_=step(a,1,1,self.path,"baseline")
        l1,_=step(b,1,1,self.path)
        self.assertFalse(np.array_equal(l0,l1))
        self.assertEqual(b.events,[("first",0),("replay",0),("first",1),("replay",1)])
    def test_zero_alpha_parity(self):
        a,b=Fixture(),Fixture()
        for i in range(10):
            l0,_=step(a,1,i,self.path,"baseline")
            l1,_=step(b,1,i,Path(3,1,5,0))
            np.testing.assert_array_equal(l0,l1)
    def test_loop_readout(self):
        a=Fixture()
        l,r=step(a,1,0,self.path,"loop")
        self.assertEqual(r["readout"],"replay")
        np.testing.assert_array_equal(l,[-1,1])
    def test_q2e_oracle(self):
        p=Q2EFeedback(Oracle())
        for x in (True,False,True,True):
            r=p.observe(x)
            self.assertLessEqual(max(abs(x) for x in r["delta"]),.125)
            self.assertIn(p.alpha(),(.04,.09,.15))
        p.freeze()
        with self.assertRaises(ValueError): p.observe(True)
    def test_first_logits_copy(self):
        class Mutating(Fixture):
            def first_pass(self,*args):
                x=super().first_pass(*args)
                self.logits=x.logits
                return x
            def replay_upper(self,*args):
                self.logits[:]=99
                return super().replay_upper(*args)
        l,_=step(Mutating(),1,0,self.path)
        np.testing.assert_array_equal(l,[1,-1])
