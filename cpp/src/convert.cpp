#include "convert.hpp"
#include "packets.hpp"
#include "physical.hpp"

namespace btbms::detail {
namespace {
BT decodeHead(const BT& t) {
    need(!t.empty() && t[0] == doubleRoot);
    return rootBT + remap(sub(t, 1), 1, -1);
}
BT encodeHead(const BT& t) {
    need(!t.empty() && t[0].empty());
    return BT{doubleRoot} + remap(sub(t, 1), 0, 1);
}

template <class X> using TipPtr = std::shared_ptr<const Tip<X>>;
// A low-name skeleton may contain nested charged trees. Use ranks of the
// actual tips in joint order rather than a separate dictionary per zone.
template <class X> std::pair<X, V<TipPtr<X>>> compressTip(const Tip<X>& t, int m) {
    V<TipPtr<X>> alphabet;
    auto collect = [&](auto&& rec, const Packet<X>& w) -> void {
        Frame frame;
        for (auto& v : w.kids) {
            alphabet.push_back(v.tip);
            rec(rec, v.low);
        }
    };
    for (auto& w : t.weak)
        collect(collect, w);
    auto less = [](auto& a, auto& b) { return tips(*a, *b) < 0; };
    std::sort(alphabet.begin(), alphabet.end(), less);
    alphabet.erase(
        std::unique(alphabet.begin(), alphabet.end(), [](auto& a, auto& b) { return *a == *b; }),
        alphabet.end());
    auto child = [&](auto&& rec, const Tree<X>& v) -> Label {
        Frame frame;
        int i = int(std::lower_bound(alphabet.begin(), alphabet.end(), v.tip, less) - alphabet.begin());
        need(i < len(alphabet) && *alphabet[i] == *v.tip, "Inconsistent nested names");
        V<Label> children;
        for (auto& a : v.low.kids)
            children.push_back(rec(rec, a));
        return step(m + i, children, labels(v.low.value));
    };
    Zones<X> g{t.body, {}};
    for (auto& w : t.weak) {
        V<Label> children;
        for (auto& a : w.kids)
            children.push_back(child(child, a));
        auto price = Label::number(children + labels(w.value).parts());
        g.names.push_back({{}, buildLabel<X>(price)});
    }
    return {dropBase(install(g)), std::move(alphabet)};
}

template <class X> Tip<X> expandTip(const X& h, int k, const V<TipPtr<X>>& alphabet, int m) {
    auto g = extractZones(fullHead(h));
    Tip<X> t;
    t.k = k;
    t.body = std::move(g.body);
    auto extract = [&](auto&& rec, const Label& label) -> Packet<X> {
        Frame frame;
        auto seq = label.parts();
        int i = 0;
        Packet<X> w;
        while (i < len(seq)) {
            int n = seq[i].top(-1);
            if (n < m)
                break;
            auto pieces = seq[i].parts();
            if (pieces.front().atom == n)
                pieces.erase(pieces.begin());
            w.kids.emplace_back(alphabet.at(n - m), rec(rec, Label::number(std::move(pieces))));
            ++i;
        }
        w.value = buildLabel<X>(Label::number(sub(seq, i)));
        return w;
    };
    for (auto& zone : g.names)
        t.weak.push_back(extract(extract, labels(zone.value)));
    return t;
}

template <class From, class To> class Translator {
    static constexpr bool bt = std::is_same_v<From, BT>;
    std::map<From, To> heads, values;
    static To moveSmall(const From& v) { return epsilon<To>(finiteIndex(v)); }

    Packet<To> change(const Packet<From>& w, int m) {
        Frame frame;
        Packet<To> out;
        for (auto& t : w.kids)
            out.kids.push_back(cross(t, m));
        out.value = expand(cnf(w.value).template map<To>(moveSmall));
        return out;
    }
    TipPtr<To> convertTip(const Tip<From>& t, int m) {
        Frame frame;
        if (t.k == doubleHost)
            return dual<To>().tip;
        if (t.k % 2) {
            Tip<To> next;
            next.k = t.k;
            for (auto& [p, w] : t.charges)
                next.charges.emplace_back(p, change(w, m));
            for (auto& x : t.high)
                next.high.push_back(cross(x, m));
            return std::make_shared<const Tip<To>>(std::move(next));
        }
        auto [h, atoms] = compressTip(t, m);
        V<TipPtr<To>> names;
        for (auto& v : atoms)
            names.push_back(convertTip(*v, m));
        auto z = head(h);
        return std::make_shared<const Tip<To>>(expandTip(z, t.k, names, m));
    }
    Tree<To> cross(const Tree<From>& v, int m) {
        return Tree<To>(convertTip(*v.tip, m), change(v.low, m));
    }
    To resolve(const From& h) {
        int m = 0;
        for (auto& x : supportLeaves(h))
            m = std::max(m, finiteIndex(x) + 1);
        V<Tree<From>> t;
        if constexpr (bt)
            t = readBT(inflate(decodeHead(h)));
        else
            t = readY(h);
        V<Tree<To>> out;
        for (auto& item : t)
            out.push_back(cross(item, m));
        if constexpr (bt)
            return writeY(out);
        else
            return encodeHead(deflate(writeBT(out)));
    }
    // Only the actual epsilon leaves of this letter are renumbered.
    To alphabet(const From& h, bool finite) {
        auto names = supportLeaves(h);
        std::map<From, From> low;
        std::map<To, To> high;
        for (int i = 0; i < len(names); ++i) {
            low.emplace(names[i], epsilon<From>(i));
            high.emplace(epsilon<To>(i), finite ? moveSmall(names[i]) : value(names[i]));
        }
        return rename(head(rename(h, low)), high);
    }
    Node<To> transport(const Node<From>& a, bool finite) {
        Frame frame;
        Node<To> r;
        r.head = finite ? head(a.head) : alphabet(a.head, false);
        for (auto& n : a.kids)
            r.kids.push_back(transport(n, finite));
        r.exponent = finite ? expand(cnf(a.exponent).template map<To>(moveSmall)) : value(a.exponent);
        return r;
    }

  public:
    To head(const From& h) {
        Frame frame;
        if (auto i = heads.find(h); i != heads.end())
            return i->second;
        To t;
        if (stable(h)) {
            t = resolve(h);
            need(stable(t), "Irreducible head not preserved");
        } else {
            auto lift = promote(h);
            Lift<To> u;
            for (auto& e : lift.old)
                u.old.push_back(moveSmall(e));
            for (auto& v : lift.high)
                u.high.push_back(head(v));
            for (auto& d : lift.word)
                u.word.push_back(pack(transport(tree(d), true)));
            t = demote(u);
        }
        heads.emplace(h, t);
        return t;
    }
    To value(const From& v) {
        Frame frame;
        if (v.empty())
            return {};
        if (auto i = values.find(v); i != values.end())
            return i->second;
        auto c = cnf(v);
        To t;
        if (!c.atom) {
            t = expand(c.template map<To>([&](const From& a) { return value(a); }));
        } else {
            From e;
            if constexpr (bt)
                e = v;
            else
                e = strong(v);
            V<To> w;
            for (auto& d : letters(e))
                w.push_back(pack(transport(tree(d), false)));
            t = joinLetters(w);
            if constexpr (bt)
                t = crown(t);
        }
        values.emplace(v, t);
        return t;
    }
};
} // namespace
BT predict(const Y& v) {
    return Translator<Y, BT>{}.value(v);
}
Y invert(const BT& v) {
    return Translator<BT, Y>{}.value(v);
}
BT predictHead(const Y& h) {
    return decodeHead(Translator<Y, BT>{}.head(h));
}
Y invertHead(const BT& b) {
    return Translator<BT, Y>{}.head(encodeHead(b));
}
} // namespace btbms::detail
