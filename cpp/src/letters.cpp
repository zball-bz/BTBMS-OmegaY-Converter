#include "arithmetic.hpp"

namespace btbms::detail {
namespace {
const Col mix = bare(1, 0), low = bare(1);
const Y anchor{1, 2, 4};

BT capBT(const BT& f, bool terminal = true) {
    BT out;
    for (int i = 0; i < len(f); ++i) {
        auto& c = f[i];
        Col v;
        for (int j = 0; j < len(c); ++j) {
            const auto& [p, h] = c[j];
            bool last = terminal && i + 1 == len(f) && j + 1 == len(c);
            bool keep = last && p == 0 && h.empty() && j == 1 && c[0].h.empty();
            v.push_back({p + !keep, capBT(h, last)});
        }
        out.push_back(std::move(v));
    }
    return out;
}
BT lift(const BT& t) {
    return BT{doubleRoot} + capBT(sub(t, 1));
}
V<BT> blocks(const BT& f) {
    V<BT> out;
    for (int i = 1; i < len(f);) {
        int j = bend(f, i + 1, 1);
        out.push_back(remap(sub(f, i, j), i, 1 - i));
        i = j;
    }
    return out;
}
BT material(BT tail, int base) {
    int count = 0;
    for (auto& tok : tokens(tail)) {
        ++count;
        if (tok[2] < base) {
            tail = remap(prefix(tail, count), 0, -base);
            auto ptr = &tail;
            while (!ptr->back().back().h.empty())
                ptr = &ptr->back().back().h;
            ptr->back().back().p = 0;
            return rootBT + tail;
        }
    }
    return rootBT + remap(std::move(tail), 0, -base);
}
// While descending into a height, the final active host slot remains
// visible with a formal top key. Only the slots before it can be consumed.
BT support(const BT& d) {
    struct Visible {
        Col col;
        V<BT> keys;
    };
    V<Visible> stack;
    BT best = rootBT;
    auto visit = [&](auto&& rec, const BT& f) -> void {
        Frame frame;
        int base = len(stack);
        for (int i = 0; i < len(f); ++i) {
            auto& c = f[i];
            int t = len(stack);
            if (!t) {
                stack.emplace_back();
                continue;
            }
            need(!c.empty());
            V<BT> keys, w;
            for (int j = 0; j < len(c); ++j) {
                auto& [p, h] = c[j];
                need(0 <= p && p < t, "Invalid relative BT parent");
                if (!h.empty()) {
                    stack.push_back({take(c, j + 1), keys});
                    rec(rec, h);
                    stack.pop_back();
                }
                auto a = key(h, t);
                keys.push_back(a);
                while (!w.empty() && w.back() < a)
                    w.pop_back();
                w.push_back(std::move(a));
            }
            if (i + 1 < len(f)) {
                int p = c.back().p;
                while (p > 0) {
                    auto& [col, vis] = stack.at(p);
                    int u = 0, v = 0;
                    while (u < len(vis) && v < len(w)) {
                        int x = cmp(vis[u], w[v]);
                        u += x <= 0;
                        v += x >= 0;
                    }
                    if (u == len(col))
                        break;
                    p = col[u].p;
                }
                if (!p) {
                    work.spend(len(f) - i);
                    auto m = material(sub(f, i + 1), t);
                    if (m > best)
                        best = std::move(m);
                }
            }
            stack.push_back({c, std::move(keys)});
        }
        stack.resize(base);
    };
    visit(visit, rootBT + d);
    BT a = rootBT;
    for (auto& e : blocks(best)) {
        if (e < d)
            break;
        append(a, remap(e, 1, len(a) - 1));
    }
    return a;
}
Y capY(Y t) {
    need(len(t) > 2);
    --t.back();
    ContextY src(t);
    Table a{{}, {L}, {L, B}};
    for (int i = 2; i < len(t); ++i) {
        auto& c = src.a[i];
        Row r{L, c[1] >= B ? B : L};
        for (int j = 1; j < i; ++j)
            r.push_back(moved(c[j], 1, 1));
        a.push_back(std::move(r));
    }
    Y u = sub(decode(a), 2);
    ++u.back();
    return u;
}
// Direct projection to the first anchor. It is only one lower bound;
// all maximal weak zones contribute as well (see PROOF §3.1).
Y anchorY(const Y& d) {
    ContextY src(baseY + d);
    Table a{{}, {L}};
    for (int j = 3; j < len(src.a); ++j) {
        const Row& c = src.a[j];
        if (d[j - 2] == 5)
            return decode(a) + Y{4};
        int bad = -1;
        for (int i = 2; i < j; ++i)
            if (c[i] == B)
                bad = i;
        if (bad < 0 && c[1] == B && c[2] == L)
            bad = 2;
        if (bad >= 0) {
            int p = last_parent(c), q = last_parent(a[bad - 1]);
            auto u = decode(a);
            u.push_back(u.at(p - 1) + 1 + u.at(bad - 1) - u.at(q));
            return u;
        }
        Row r{L};
        for (int i = 2; i < j; ++i)
            r.push_back(moved(c[i], 2, -1));
        a.push_back(std::move(r));
    }
    return decode(a);
}
Y support(const Y& d) {
    auto best = anchorY(d);
    for (int i = 1; i < len(d);) {
        N m = owner(d, i);
        if (d[i] != m + 1) {
            ++i;
            continue;
        }
        Y z{1};
        int j = ystop(d, i + 1, m);
        for (int k = i; k < j; ++k) {
            N n = d[k] - m + 1;
            if (k > i && n < 4)
                break;
            z.push_back(n);
        }
        if (z > best)
            best = std::move(z);
        i = j;
    }
    for (int i = 2; i < len(best);) {
        int j = ystop(best, i + 1, best[i]);
        if (sub(best, i, j) < d)
            return take(best, i);
        i = j;
    }
    return best;
}
Y raiseY(const Y& d) {
    ContextY src(baseY + d);
    auto a = take(src.a, 3);
    for (int i = 2; i < len(src.a); ++i) {
        auto& c = src.a[i];
        Row v{c[0], c[1], c[1]};
        for (int j = 2; j < i; ++j)
            v.push_back(moved(c[j], 2, 1));
        a.push_back(std::move(v));
    }
    return sub(decode(a), 3);
}
Y lowerY(const Y& d) {
    ContextY src(anchor + d);
    Table a{{}, {L}};
    for (int i = 3; i < len(src.a); ++i) {
        auto& c = src.a[i];
        need(c[2] == c[1], "Cannot remove the raised anchor");
        Row v{c[0], c[1]};
        for (int j = 3; j < i; ++j)
            v.push_back(moved(c[j], 3, -1));
        a.push_back(std::move(v));
    }
    return sub(decode(a), 2);
}
template <class F> void events(const Y& t, F handle) {
    for (int j = 3; j < len(t);) {
        N m = owner(t, j);
        N delta = t[j] - m;
        if (!handle(j, delta))
            break;
        j = delta == 1 ? ystop(t, j, m) : j + 1;
    }
}
Y hat(const Y& t) {
    if (t == anchor)
        return {};
    N last = 0;
    events(t, [&](int, const N& d) {
        last = d;
        return true;
    });
    auto w = sub(t, 2);
    if (last == 3)
        --w.back();
    return w;
}
Y demand(const Y& d) {
    if (len(d) == 1 || d[1] <= 7)
        return anchor;
    Y t = baseY + d, v = t;
    events(t, [&](int i, const N& delta) {
        if (t[i] <= 7) {
            v = take(t, i);
            return false;
        }
        if (delta == 2) {
            v = take(t, i);
            v.push_back(t[i] + 1);
            return false;
        }
        return true;
    });
    return v;
}
} // namespace
N owner(const Y& t, int i) {
    for (int j = i - 1; j >= 0; --j)
        if (t[j] < t[i])
            return t[j];
    throw std::logic_error("Missing smaller predecessor");
}
V<BT> letters(const BT& t) {
    int j = find_ix(t, doubleRoot);
    V<BT> out;
    for (auto& d : blocks(t))
        if (d.front() == doubleRoot)
            out.push_back(std::move(d));
    if (j > 1) {
        BT h = lift(take(t, j));
        if (out.empty() || h >= out.front())
            out.insert(out.begin(), std::move(h));
    }
    return out;
}
V<Y> letters(const Y& t) {
    int i = find_ix(t, N(4));
    auto w = chunks(t, 4, i);
    if (i > 2) {
        Y h = capY(take(t, i));
        if (w.empty() || h >= w.front())
            w.insert(w.begin(), std::move(h));
    }
    return w;
}
BT joinLetters(const V<BT>& w) {
    if (w.empty())
        return rootBT;
    BT a = support(w[0]);
    int start = a != rootBT && lift(a) == w[0];
    for (int i = start; i < len(w); ++i)
        append(a, remap(w[i], 1, len(a) - 1));
    return a;
}
Y joinLetters(const V<Y>& w) {
    if (w.empty())
        return baseY;
    auto a = support(w[0]);
    int start = a != baseY && capY(a) == w[0];
    for (int j = start; j < len(w); ++j)
        append(a, w[j]);
    return a;
}
Node<BT> tree(const BT& d) {
    Frame frame;
    Node<BT> n;
    int i = find_ix(d, low);
    for (int j = i; j < len(d); ++j)
        n.exponent.push_back(d[j] == low ? Col{} : remap(d[j], 0, -i - 1));
    int h = find_ix(d, mix);
    n.head = take(d, std::min(i, h));
    while (h < i) {
        int j = std::min(i, find_ix(d, mix, h + 1));
        n.kids.push_back(tree(BT{doubleRoot} + remap(sub(d, h + 1, j), h + 1, -h)));
        h = j;
    }
    return n;
}
Node<Y> tree(const Y& d) {
    Frame frame;
    need(!d.empty());
    int i = find_ix(d, d.front() + 1);
    Y thinWord{1};
    for (int j = i; j < len(d); ++j)
        thinWord.push_back(d[j] - d.front() + 1);
    Node<Y> v;
    v.exponent = expand(thinLog(thinWord));
    N limit = 2 * d.front() - 2;
    int start = 0;
    for (int j = 1; j <= i; ++j)
        if (j == i || d[j] <= limit) {
            auto f = sub(d, start, j);
            if (!start)
                v.head = std::move(f);
            else {
                for (auto& x : f)
                    x += 2 - d[0];
                v.kids.push_back(tree(f));
            }
            if (j < i) {
                start = j;
                limit = d[j];
            }
        }
    return v;
}
BT pack(const Node<BT>& n) {
    Frame frame;
    BT out = n.head;
    for (auto& kid : n.kids) {
        out.push_back(mix);
        append(out, remap(sub(pack(kid), 1), 1, len(out) - 1));
    }
    int k = len(out) + 1;
    for (auto& c : n.exponent)
        out.push_back(c.empty() ? low : remap(c, 0, k));
    return out;
}
Y pack(const Node<Y>& n) {
    Frame frame;
    auto out = n.head;
    for (auto& kid : n.kids)
        for (auto& a : pack(kid))
            out.push_back(a + n.head.front() - 2);
    if (!n.exponent.empty())
        for (auto& v : sub(thin(cnf(n.exponent)), 1))
            out.push_back(v + n.head.front() - 1);
    return out;
}
V<Y> raisedLetters(const Y& t) {
    int i = find_ix(t, N(7));
    auto h = hat(take(t, i));
    V<Y> r;
    for (auto& x : chunks(t, 7, i))
        r.push_back(lowerY(x));
    if (!h.empty() && (r.empty() || h >= r[0]))
        r.insert(r.begin(), std::move(h));
    return r;
}
Y raisedRestore(const V<Y>& w) {
    if (w.empty())
        return anchor;
    Y t = demand(w[0]);
    int start = hat(t) == w[0];
    for (int i = start; i < len(w); ++i)
        append(t, raiseY(w[i]));
    return t;
}
bool stable(const Y& h) {
    if (len(h) < 2 || std::any_of(h.begin() + 1, h.end(), [](auto& d) { return d < 8; }))
        return false;
    N last = 0;
    events(baseY + h, [&](int, const N& d) {
        last = d;
        return d != 2;
    });
    return last != 2 && last != 3;
}
bool stable(const BT& h) {
    if (len(h) < 2 || find_ix(h, bare(1, 1), 1) < len(h))
        return false;
    auto tail = &h.back();
    while (!tail->back().h.empty())
        tail = &tail->back().h.back();
    if (*tail == bare(tail->front().p, 1))
        return false;
    auto ok = [&](auto&& rec, const BT& f, int start) -> bool {
        for (int i = start; i < len(f);) {
            auto& c = f[i];
            int p = c.front().p;
            if (c == bare(p, 0))
                return false;
            if (c == bare(p))
                i = bend(f, i + 1, p);
            else {
                for (auto& slot : c)
                    if (!rec(rec, slot.h, 0))
                        return false;
                ++i;
            }
        }
        return true;
    };
    return ok(ok, h, 1);
}
} // namespace btbms::detail
