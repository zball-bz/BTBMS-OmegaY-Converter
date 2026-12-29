"""默认父表与每个至多三槽的 J₁、裸孩子合并后核对。"""

from full.embedding import bt_standard

from . import j_mixed_names as names
from . import j_named_column as column
from .j_named_forest_checks import _family


def audit(stride=10, width=3):
    words = {}
    count = 0
    for t in list(_family())[::stride]:
        count += 1
        words[t] = names.invert(t)
        for m in range(1, width + 1):
            for i in range(m + 1):
                goal = column._make(t, i, m - i)
                if not bt_standard(goal):
                    continue
                y = column.invert(goal)
                assert column.predict(y) == goal
                words[goal] = y
    prev = ()
    for b in sorted(words):
        assert prev < words[b]
        prev = words[b]
    return count, len(words) - count


if __name__ == "__main__":
    print(audit())
