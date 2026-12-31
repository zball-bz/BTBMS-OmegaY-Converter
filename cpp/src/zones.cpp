#include "zones.hpp"

namespace btbms::detail {
Zones<Y> extractZones(const Y& input, bool promotion) {
    Zones<Y> g;
    Y t = promotion ? baseY + input : input;
    int j = promotion ? 3 : 2;
    g.body = take(t, j);
    while (j < len(t)) {
        N m = owner(t, j);
        if (t[j] >= m + (promotion ? 3 : 2)) {
            g.body.push_back(t[j++]);
            continue;
        }
        auto& w = g.names.emplace_back();
        if (promotion)
            while (j < len(t) && t[j] == m + 2) {
                int e = ystop(t, j + 1, m + 2);
                Y d;
                for (; j < e; ++j)
                    d.push_back(t[j] - m + 2);
                w.kids.push_back(std::move(d));
            }
        Y z{1};
        int e = ystop(t, j, m);
        for (; j < e; ++j)
            z.push_back(t[j] - m + 1);
        w.value = expand(thinLog(z));
        g.body.push_back(-m);
    }
    return g;
}
Y install(const Zones<Y>& g, bool promotion) {
    Y y;
    int i = 0;
    for (auto& v : g.body) {
        if (v >= 0)
            y.push_back(v);
        else {
            auto& w = g.names.at(i++);
            for (auto& kid : w.kids)
                for (auto& x : kid)
                    y.push_back(x - v - 2);
            for (auto& x : sub(thin(cnf(w.value)), 1))
                y.push_back(x - v - 1);
        }
        if (len(y) > MaxLength)
            too_big();
    }
    need(i == len(g.names));
    return promotion ? sub(y, 2) : y;
}
Zones<BT> extractZones(const BT& t, bool promotion) {
    Zones<BT> g;
    auto rec = [&](auto&& run, const BT& f, Ids stack, int next) -> BT {
        Frame frame;
        BT out;
        auto id = [&](int x) {
            int p = stack.at(x);
            need(p >= 0, "Discarded parent in weak zone");
            return p;
        };
        for (int i = 0; i < len(f);) {
            auto& c = f[i];
            int p = c.empty() ? -1 : c.front().p;
            Col low = bare(p);
            if (!c.empty() && (c == low || (promotion && c == bare(p, 0)))) {
                int a = i, base = len(stack) - i;
                int stop = bend(f, i + 1, p);
                auto& layer = g.names.emplace_back();
                if (promotion)
                    while (i < stop && f[i] == bare(p, 0)) {
                        int j = std::min(stop, bend(f, i + 1, p + 1));
                        int r = base + i;
                        layer.kids.push_back(BT{doubleRoot} + remap(sub(f, i + 1, j), r, 1 - r));
                        i = j;
                    }
                int r = base + i;
                for (; i < stop; ++i)
                    layer.value.push_back(f[i] == low ? Col{} : remap(f[i], 0, -r));
                out.push_back(bare(-1 - id(p)));
                stack.resize(len(stack) + i - a, -1);
            } else {
                Col v;
                for (auto& s : c) {
                    int x = id(s.p);
                    v.push_back({x, s.h.empty() ? BT{} : run(run, s.h, stack + Ids{next}, next + 1)});
                }
                out.push_back(std::move(v));
                stack.push_back(next++);
                ++i;
            }
        }
        return out;
    };
    if (promotion)
        g.body = rootBT + rec(rec, sub(t, 1), Ids{-1, 0}, 1);
    else
        g.body = rec(rec, t, {}, 0);
    return g;
}
BT install(const Zones<BT>& g, bool promotion) {
    int i = 0;
    auto rec = [&](auto&& run, const BT& f, Ids stack, int n) -> BT {
        Frame frame;
        BT t;
        for (auto& c : f) {
            if (!c.empty() && c.front().p < 0) {
                int x = stack.at(-1 - c.front().p);
                auto& w = g.names.at(i++);
                for (auto& kid : w.kids) {
                    t.push_back(bare(x, 0));
                    append(t, remap(sub(kid, 1), 1, n - 1));
                    n += len(kid);
                }
                for (auto& v : w.value)
                    t.push_back(v.empty() ? bare(x) : remap(v, 0, n));
                n += len(w.value);
            } else {
                Col v;
                for (auto& s : c)
                    v.push_back(
                        {stack.at(s.p), s.h.empty() ? BT{} : run(run, s.h, stack + Ids{n}, n + 1)});
                t.push_back(std::move(v));
                stack.push_back(n++);
            }
        }
        return t;
    };
    auto out = promotion ? BT{doubleRoot} + rec(rec, sub(g.body, 1), Ids{1}, 2) : rec(rec, g.body, {}, 0);
    need(i == len(g.names));
    return out;
}
Label step(int i, const V<Label>& children, const Label& tail) {
    Label atom = Label::leaf(i);
    auto seq = children + tail.parts();
    if (seq.empty() || seq.front().compare(atom) <= 0)
        seq.insert(seq.begin(), atom);
    return Label::number(std::move(seq));
}

template <class X> Lift<X> promote(const X& h) {
    auto g = extractZones(h, true);
    std::set<X> lo, hi;
    auto scan = [&](auto&& visit, const Node<X>& n) -> void {
        hi.insert(n.head);
        cnf(n.exponent).leaves(lo);
        for (auto& t : n.kids)
            visit(visit, t);
    };
    for (auto& w : g.names) {
        cnf(w.value).leaves(lo);
        for (auto& v : w.kids)
            scan(scan, tree(v));
    }
    Lift<X> a;
    a.old.assign(lo.begin(), lo.end());
    a.high.assign(hi.begin(), hi.end());
    auto ord = [&](const X& v) {
        return cnf(v).template map<int>([&](const X& e) { return index(a.old, e); });
    };
    auto encode = [&](auto&& rec, const Node<X>& n) -> Label {
        V<Label> kids;
        for (auto& x : n.kids)
            kids.push_back(rec(rec, x));
        return step(len(a.old) + index(a.high, n.head), kids, ord(n.exponent));
    };
    for (auto& w : g.names) {
        V<Label> seq;
        for (auto& x : w.kids)
            seq.push_back(encode(encode, tree(x)));
        w.value = buildLabel<X>(Label::number(seq + ord(w.value).parts()));
        w.kids.clear();
    }
    auto z = install(g);
    if constexpr (std::is_same_v<X, Y>)
        a.word = raisedLetters(z);
    else
        a.word = letters(z);
    return a;
}
template <class X> X demote(const Lift<X>& a) {
    X z = joinLetters(a.word);
    if constexpr (std::is_same_v<X, Y>)
        z = raisedRestore(letters(z));
    auto g = extractZones(z);
    int m = len(a.old);
    auto rec = [&](auto&& read, const Label& t) -> Layer<X> {
        Frame frame;
        auto seq = t.parts();
        Layer<X> out;
        int i = 0;
        for (; i < len(seq); ++i) {
            int h = seq[i].top(-1);
            if (h < m)
                break;
            auto v = seq[i].parts();
            if (v.front().atom == h)
                v.erase(v.begin());
            auto r = read(read, Label::number(std::move(v)));
            Node<X> n{a.high.at(h - m), {}, std::move(r.value)};
            for (auto& d : r.kids)
                n.kids.push_back(tree(d));
            out.kids.push_back(pack(n));
        }
        out.value =
            expand(Label::number(sub(seq, i)).template map<X>([&](int j) { return a.old.at(j); }));
        return out;
    };
    for (auto& w : g.names)
        w = rec(rec, labels(w.value));
    return install(g, true);
}

template <class X> V<X> supportLeaves(const X& h) {
    auto g = extractZones(fullHead(h));
    std::set<X> v;
    for (auto& w : g.names)
        cnf(w.value).leaves(v);
    return V<X>(v.begin(), v.end());
}
template <class X> X rename(const X& h, const std::map<X, X>& map) {
    if (map.empty())
        return h;
    auto g = extractZones(fullHead(h));
    for (auto& w : g.names)
        w.value = expand(cnf(w.value).template map<X>([&](const X& e) { return map.at(e); }));
    return dropBase(install(g));
}
template Lift<BT> promote(const BT&);
template Lift<Y> promote(const Y&);
template BT demote(const Lift<BT>&);
template Y demote(const Lift<Y>&);
template V<BT> supportLeaves(const BT&);
template V<Y> supportLeaves(const Y&);
template BT rename(const BT&, const std::map<BT, BT>&);
template Y rename(const Y&, const std::map<Y, Y>&);
} // namespace btbms::detail
