import unittest
from pilot import capacity

class Admission(unittest.TestCase):
    def test_pressure(self):
        for field,value in [('available',2047),('cpu_c',90),('gpu_c',82),('full_psi',6)]:
            s={'available':4096,field:value}
            self.assertEqual(capacity(s,None,2,2048,False),0)
    def test_swap(self):
        prev=dict(available=4096,pages_in=0,pages_out=0,t=0)
        now=dict(prev,t=1)
        self.assertEqual(capacity(now,prev,2,2048,True),2)
        now['pages_out']=100000
        self.assertEqual(capacity(now,prev,2,2048,False),1)
        self.assertEqual(capacity(now,prev,2,2048,True),0)
