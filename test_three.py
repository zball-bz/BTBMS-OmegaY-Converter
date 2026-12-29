"""三位标准词整行及跨高度反读。"""
from __future__ import annotations
import unittest
from experimental.three import Three, parameters, read_form, total,compact,adjacent
from experimental import three_checks
from full import weak_y as w, calibrated as ca
from low.native_bt import show_bt,bt_step
from convert import compute, pair
from test_high import explicit

class ThreeTests(unittest.TestCase):
    def test_all_rows(self):
        for a in range(1,10):
            self.assertFalse(w.standard((1,a,total(a)+1)))
            prior=None
            for b in range(1,total(a)+1):
                v=Three(a,b)
                y=v.y()
                self.assertTrue(w.standard(y))
                if a<b<=v.top:
                    s=w.encode(y)[-1]
                    self.assertEqual(parameters(a,b),(w.degree(s[0]),s[1][0][2],w.degree(s[1])))
                code=v.form()
                self.assertEqual(read_form(code),v)
                self.assertEqual(explicit(compact(code)),show_bt(v.bt()))
                self.assertEqual(adjacent(False,y,a),(v,None,True))
                if prior:
                    self.assertLess(prior,code)
                prior=code
                if a<=7:
                    self.assertEqual(pair('y',y,roundtrip=True)[1],v.bt())
                    self.assertEqual(pair('bt',v.bt(),roundtrip=True)[0],y)
                    self.assertEqual(ca.compare(y,v.bt()),0)

    def test_physical(self):
        self.assertGreater(three_checks.sweep(2,1)['drop_d'],0)
        for x in three_checks.terms(3):
            for n in (1,2):
                y=w.step(x.y(),n)
                tags,i,j,k=x.spec()
                self.assertEqual(len(y),n+2)
                for c,row in enumerate(w.encode(y)[1:],1):
                    self.assertEqual(row[0],three_checks.price(0,x.d+1))
                    for p in range(1,c):
                        self.assertEqual(row[p],three_checks.port(x,0,p))
                m=n+int(tags=='rep' and k==j and j>1)
                self.assertEqual(bt_step(x.bt(),m),
                    three_checks.gr.decode(x.form()[:-1]+three_checks.row(x,1,0,n)))

    def test_locate(self):
        for a,b in ((4,9),(4,10),(4,11),(4,12),(4,13),(5,20),(5,25)):
            y=f"1,{a},{b}"
            z=Three(a,b)
            t=compute('three',y,compact=True)
            self.assertEqual(t['y'],y)
            self.assertEqual(explicit(t['bt']),show_bt(z.bt()))
            self.assertEqual(compute('locate-bt',show_bt(z.bt()))['result'],y)
            self.assertEqual(compute('locate-y',y)['result'],show_bt(z.bt()))
            self.assertEqual(ca.compare(z.y()+(1,),Three(a,b+1).bt()),-1)
            self.assertEqual(ca.compare(z.y()+(1,),z.bt()),1)
        with self.assertRaises(ValueError):compute('three','3,11')
        with self.assertRaises(ValueError):compute('three','4,0')

    def test_big(self):
        a=10**40+3
        for b in (1,2*a,2*a+1,total(a)//2,total(a)-3*a+5,total(a)):
            v=Three(a,b)
            self.assertEqual(read_form(v.form()),v)
            s=compute('three',f'{a},{b}',compact=True)
            self.assertLess(len(s['bt']),500)
            self.assertEqual(s['maximum'],total(a))
            self.assertEqual(s['y'],f"1,{a},{b}")
            self.assertTrue(w.standard(v.y()))
            if v.spec()[0]!='diagonal':
                self.assertEqual(compute('locate-y',s['y'],compact=True)['result'],s['bt'])

if __name__=='__main__':unittest.main()
