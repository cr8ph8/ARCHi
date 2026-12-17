import random
import unittest
import numpy as np
from archi_repe.bdh_experiment import (episode,tokens,dense_and_state,reference_update,choose,LANES)

class ExperimentTests(unittest.TestCase):
    def test_exclusive_state_equivalence(self):
        rng=np.random.default_rng(19)
        for t in (1,3,17):
            q=rng.normal(size=(t,8)); v=rng.normal(size=(t,4))
            dense,recurrent=dense_and_state(q,v)
            np.testing.assert_allclose(dense,recurrent,atol=1e-12)
            np.testing.assert_array_equal(recurrent[0],np.zeros(4))
    def test_actual_repo_numerical_core(self):
        q=[.5]*3
        result=reference_update(q,"retain",True)
        np.testing.assert_allclose(result["candidate"],[.625,.5,.5])
        np.testing.assert_allclose(result["coupled"],[.0625,-.015625,0])
    def test_bounded_and_finite(self):
        q=[.5]*3
        rng=random.Random(1)
        for i in range(100):
            out=reference_update(q,rng.choice(LANES),rng.choice([True,False]))
            self.assertLessEqual(np.linalg.norm(out["delta"]),.125+1e-14)
            self.assertTrue(all(0<=x<=1 for x in out["candidate"]))
            q=out["candidate"]
    def test_episode_and_token_budget(self):
        for i in range(30):
            ex,key,target=episode(random.Random(i),12)
            self.assertEqual(dict(ex)[key],target)
            for lane in LANES:
                self.assertLessEqual(len(tokens(ex,key,lane)),17)
                self.assertEqual(tokens([],key,lane),[key])
        self.assertEqual(episode(random.Random(4)),episode(random.Random(4)))
    def test_adapter_actually_changes_action(self):
        self.assertEqual(choose([.5]*3,[0]*3),"retain")
        self.assertEqual(choose([.5,.8,.4],[0]*3),"expand")

if __name__=="__main__":
    unittest.main()
