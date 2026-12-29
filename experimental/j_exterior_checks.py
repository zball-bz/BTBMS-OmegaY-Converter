"""核对多早名构造的原生输入输出及结构识别。"""

from itertools import combinations_with_replacement

from full import weak_y as wy
from full.embedding import bt_standard

from .j_branch_checks import _cores
from .j_exterior import _path, inverse, named_list


def audit():
    n = 0
    for b in _cores(3):
        for m in range(2):
            for count in range(1, 4):
                for rev in combinations_with_replacement(_path(b), count):
                    for inside in ((), (((),),)):
                        for r in range(4):
                            target, y = named_list(b, m, rev[::-1], inside, r)
                            assert bt_standard(target) and wy.standard(y)
                            assert inverse(target) == y
                            n += 1
    return n


if __name__ == "__main__":
    print(audit())
