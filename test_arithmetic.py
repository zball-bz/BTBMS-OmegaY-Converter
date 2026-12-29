"""原生 Y 运算、共同不动点、嵌套分块及各段边界。"""
import unittest

import convert as ui
from experimental import ladder, last_root, mixed_shared, reverse_open
from full import (
    embedding,finite,groups,marked,normal_y,ordinal_y as oy,
    static_bt as sb,static_y as sy,theta_bt as tb,theta_y as ty,
    veblen_y as vy,weak_y as wy,
)
from low import bridge as low
from low.native_bt import bt_step,parse_bt,show_bt

class Arithmetic(unittest.TestCase):
    def test_shortcuts(self):
        a=(1,4,5,8,18,26,21,31,40,69)
        for fast,n in [(True,3),(False,7)]:
            changes=[]
            self.assertEqual(normal_y.normalize(a,shortcuts=fast,trace=changes.append),(1,4,5,9))
            self.assertEqual(len(changes),n)
            if not fast:
                self.assertTrue(changes[0].spacer)

    def test_operations(self):
        for y in [(),(1,),(1,1),(1,2),(1,2,2),(1,3),(1,4),(1,3,8,10),
                  low.Y_OMEGA,low.Y_MAX,(1,2,4,1,2,5,1,3)]:
            t=oy.thin(y)
            self.assertTrue(oy.is_thin(t))
            self.assertEqual(normal_y.normalize(t),normal_y.normalize(y))
            self.assertEqual(oy.log_omega(oy.power((1,2),t)),normal_y.normalize(y))
            self.assertEqual(vy.phi((1,),y),oy.epsilon(y))
        self.assertEqual(oy.exp_omega((1,1)),(1,2,2))
        self.assertEqual(oy.multiply((1,2),(1,1)),(1,2,1,2))
        self.assertEqual(vy.gamma(()),(1,2,4,6,8))

    def test_dynamic_fixed(self):
        self.assertEqual(ty.theta(()),())
        self.assertEqual(ty.theta((1,)),low.Y_OMEGA)
        self.assertEqual(ty.theta((1,1)),low.Y_V)
        self.assertEqual(ty.next_fixed(marked.R),tb.Y_TOP)
        for w in [low.Y_OMEGA,low.Y_MAX,tb.Y_TOP,groups.Y_TOP,(1,4)]:
            self.assertTrue(sy.fixed(w))
            self.assertEqual(sy.materialize(sb.tag(w)),w)
            self.assertEqual(sy.next_fixed(w),ty.at(w,(1,)))
        self.assertFalse(sy.fixed((1,3)))

class Intervals(unittest.TestCase):
    def test_mounted(self):
        for mod in [marked,finite,sb,tb,groups]:
            self.assertEqual(mod.from_BT(mod.BT_TOP),mod.Y_TOP)
            for i in range(4):
                b=bt_step(mod.BT_TOP,i)
                y=mod.from_BT(b)
                self.assertEqual(ladder.predict(y),b)
                self.assertEqual(mod.to_BT(y),b)
        for n in range(5):
            self.assertEqual(bt_step(sb.BT_TOP,n),sb.anchor_at(n+1))
            self.assertEqual(wy.step(sb.Y_TOP,n),sb.value_at(n+1))
            self.assertEqual(bt_step(tb.BT_TOP,n+1),tb.lift(sb.B0,bt_step(tb.BT_TOP,n)))
            b=bt_step(groups.BT_TOP,n)
            self.assertEqual(b,groups.render(groups.step(groups.TOP,n)))
            self.assertEqual(groups.score(b),wy.step(groups.Y_TOP,n))

    def test_visible_frames(self):
        for path in [(2,2,3,1),(3,0,2,2),(1,3,2,1,0),(1,0,3,0,2)]:
            t=groups.TOP
            for n in path:
                if not t or t[-1]==groups.GROUP:
                    break
                b=groups.render(t)
                self.assertEqual(normal_y.normalize(groups.as_y(t,verify=True)),groups.score(b))
                t=groups.step(t,n)
                self.assertEqual(groups.render(t),bt_step(b,n))

    def test_new_cli(self):
        for z in ui.METHODS:
            ys=low.show_y(z.source_max)
            bs=show_bt(z.target_max)
            needed=z not in ui.DERIVED
            a=ui.compute("y",ys,candidate=needed,roundtrip=True,through=3)
            self.assertEqual(a["bt"], bs)
            self.assertEqual(a["mode"], z.key)
            self.assertEqual(ui.compute("bt",bs,candidate=needed)["y"],ys)
            if z.target_max<=ui.MULTI.target_max:
                self.assertEqual(ui.compute("direct", bs,candidate=True)["result"],ys)
            else:
                with self.assertRaises(ValueError):
                    ui.compute("direct", bs,candidate=True)
        self.assertEqual(ui.compute("direct","(0)(1^(2))(2^(3))")["raw_y"],"1,2,5,7,10,5")
        with self.assertRaises(ValueError):
            ui.compute("direct",show_bt(mixed_shared.B_ONE))

    def test_revised_repeated_key(self):
        for y,b in [
                (mixed_shared.Y_ONE,mixed_shared.B_ONE),
                (mixed_shared.Y_TWO,mixed_shared.B_TWO),
                (mixed_shared.Y_END,mixed_shared.B_END),
                (mixed_shared.Y_TOP,mixed_shared.B_TOP)]:
            self.assertEqual(mixed_shared.predict(y),b)
            self.assertEqual(normal_y.normalize(reverse_open.compile_bt(b)),y)
            self.assertLess(y,(1,3,8,10))
        for n in (0,1,2):
            mixed_shared.verify_branch(n)

    def test_last_root_bound(self):
        for y in [(1,2),(1,3),(1,3,8,10),(1,3,8,9,2,5,13,21,25)]:
            b=last_root.embed(y)
            self.assertEqual(last_root.inverse(b),y)
            self.assertTrue(embedding.bt_standard(b))
            for n in range(3):
                self.assertEqual(bt_step(last_root.cap(y),n),last_root.embed(wy.step(y,n)))
        self.assertLess(parse_bt("(0)(1^(2,2))"),last_root.BOUND)

if __name__=="__main__":
    unittest.main()
