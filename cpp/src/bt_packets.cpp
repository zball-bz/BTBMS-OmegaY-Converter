#include "packets.hpp"

namespace btbms::detail {
namespace {
BPacket packet(const BT& t, int base, int i, int end, int u, const Ids& path);

BT core(const BT& f, int j, int end, int base, int q, const Ids& path, Ids ids, int n, V<BPacket>& weak) {
    Frame frame;
    BT out;
    while (j < end) {
        auto& c = f[j];
        int u = c.at(0).p;
        if (c == bare(u) || (c.size() > 1 && c[1].p < q)) {
            int e = std::min(end, bend(f, j + 1, u));
            weak.push_back(packet(f, base, j, e, u, path));
            need(ids.at(u) >= 0);
            out.push_back(bare(-1 - ids.at(u)));
            j = e;
        } else {
            need(len(ids) == base + j);
            ids.push_back(n);
            Col v;
            for (auto& s : c) {
                int p = ids.at(s.p);
                need(p >= 0);
                v.push_back({p, s.h.empty()
                                    ? BT{}
                                    : core(s.h, 0, len(s.h), base + j + 1, q, path, ids, n + 1, weak)});
            }
            out.push_back(std::move(v));
            ++n;
            ++j;
        }
        ids.resize(base + j, -1);
    }
    return out;
}
BTree child(const BT& t, int base, int i, int end, const Ids& path) {
    Frame frame;
    auto c = t.at(i);
    int h = 0;
    while (h < len(c) && c[h].h.empty())
        ++h;
    if (h < 2) {
        auto s = Slot{c.at(h).p, {}};
        c.insert(c.begin() + h, 2 - h, s);
    }
    int j = index(path, c.at(1).p), z = base + i;
    auto active = take(path, j + 1);
    if (len(c) >= 3) {
        PriceList<BT> r;
        for (int a = 2; a < len(c); ++a) {
            auto& [p, height] = c[a];
            int d = 0;
            while (d < len(height) && height[d] == bare(z, z))
                ++d;
            r.emplace_back(index(active, p), up<BT>(d, packet(height, z + 1, d, len(height), z, active)));
        }
        return charged<BT>(sat(j), std::move(r), packet(t, base, i + 1, end, z, active + Ids{z}));
    }
    int q = active.back(), k = i + 1;
    while (k < end) {
        auto& v = t[k];
        if (v[0] == Slot{z, {}} && (len(v) == 1 || v[1].p < q || (v[1].p == q && v[1].h.empty())))
            break;
        ++k;
    }
    Ids idx(z + 1, -1);
    idx.at(q) = 0;
    idx[z] = 1;
    BTip tip;
    tip.k = 2 * j;
    tip.body =
        BT{Col{}, doubleRoot} + core(t, i + 1, k, base, q, take(active, j), std::move(idx), 2, tip.weak);
    return BTree(std::move(tip), packet(t, base, k, end, z, active));
}
BPacket packet(const BT& t, int base, int i, int end, int u, const Ids& path) {
    BPacket v;
    while (i < end) {
        if (t[i] == bare(u)) {
            int z = base + i;
            for (; i < end; ++i)
                v.value.push_back(t[i] == bare(u) ? Col{} : remap(t[i], 0, -z));
            break;
        }
        int j = std::min(end, bend(t, i + 1, base + i));
        v.kids.push_back(child(t, base, i, j, path));
        i = j;
    }
    return v;
}
void put(BT& out, int base, int u, const Ids& path, const BTree& item);
void children(BT& out, int base, int u, const Ids& path, const BPacket& w) {
    for (auto& x : w.kids)
        put(out, base, u, path, x);
    int k = base + len(out);
    for (auto& c : w.value)
        out.push_back(c.empty() ? bare(u) : remap(c, 0, k));
}
void put(BT& out, int base, int u, const Ids& path, const BTree& item) {
    Frame frame;
    if (len(out) >= MaxAtoms)
        too_big();
    auto& t = *item.tip;
    int z = base + len(out), n = t.k / 2;
    auto active = take(path, n + 1);
    need(n < len(path), "Insufficient BT ancestors");
    Col c = bare(u, active.back());
    if (t.k % 2) {
        for (auto& [j, v] : t.charges) {
            int p = active.at(j);
            BT h;
            if (!v.empty()) {
                auto [d, w] = split(v);
                h.assign(d, bare(z, z));
                children(h, z + 1, z, active, w);
                while (!c.empty() && c.back().p == p && c.back().h < h)
                    c.pop_back();
            }
            c.push_back({p, std::move(h)});
        }
        out.push_back(std::move(c));
        for (auto& k : t.high)
            put(out, base, z, active + Ids{z}, k);
    } else {
        out.push_back(std::move(c));
        int next = 0;
        auto inner = [&](auto&& run, const BT& f, int start, Ids stack) -> BT {
            Frame here;
            BT a;
            for (auto& v : f) {
                if (!v.empty() && v[0].p < 0) {
                    children(a, start, stack.at(-1 - v[0].p), take(active, n), t.weak.at(next++));
                } else {
                    int w = start + len(a);
                    stack.push_back(w);
                    Col b;
                    for (auto& s : v)
                        b.push_back({stack.at(s.p), s.h.empty() ? BT{} : run(run, s.h, w + 1, stack)});
                    a.push_back(std::move(b));
                }
            }
            return a;
        };
        append(out, inner(inner, sub(t.body, 2), z + 1, Ids{active.back(), z}));
        need(next == len(t.weak));
    }
    children(out, base, z, active, item.low);
}
} // namespace
// Work directly on the table with its actual empty root. No re-encoding
// of the outside double-root letter is needed on this side.
V<BTree> readBT(const BT& t) {
    auto v = packet(t, 0, 1, len(t), 0, {0});
    need(v.value.empty() &&
             std::all_of(v.kids.begin(), v.kids.end(), [](auto& x) { return x.tip->k == 1; }),
         "Bad outer BT roots");
    return v.kids;
}
BT writeBT(const V<BTree>& trees) {
    BT t = rootBT;
    for (auto& item : trees)
        put(t, 0, 0, {0}, item);
    return t;
}
} // namespace btbms::detail
