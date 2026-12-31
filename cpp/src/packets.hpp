#pragma once
#include "zones.hpp"
namespace btbms::detail {
// The common language of an irreducible head: a forest plus an ordinary
// remainder. Odd tips carry payments. Even tips carry a double-root
// skeleton with a packet for each weak zone.
constexpr int doubleHost = 1 << 25;
inline int sat(int j) {
    return 2 * j + 1;
}
template <class X> struct Tree;
template <class X> struct Packet {
    V<Tree<X>> kids;
    X value;
    bool empty() const { return kids.empty() && value.empty(); }
    bool operator==(const Packet&) const = default;
};
template <class X> using PriceList = V<std::pair<int, Packet<X>>>;
template <class X> struct Tip {
    int k = 0;
    PriceList<X> charges;
    V<Tree<X>> high;
    X body;
    V<Packet<X>> weak;
    bool operator==(const Tip&) const = default;
};
template <class X> struct Tree {
    std::shared_ptr<const Tip<X>> tip;
    Packet<X> low;
    explicit Tree(Tip<X> t, Packet<X> p = {})
        : tip(std::make_shared<const Tip<X>>(std::move(t))), low(std::move(p)) {}
    explicit Tree(std::shared_ptr<const Tip<X>> t, Packet<X> p = {})
        : tip(std::move(t)), low(std::move(p)) {}
    bool operator==(const Tree& b) const { return (tip == b.tip || *tip == *b.tip) && low == b.low; }
};
template <class X> Tree<X> charged(int own, PriceList<X> r, Packet<X> below) {
    Tip<X> t;
    t.k = own;
    t.charges = std::move(r);
    int i = 0;
    while (i < len(below.kids) && below.kids[i].tip->k > own)
        ++i;
    t.high = take(below.kids, i);
    below.kids.erase(below.kids.begin(), below.kids.begin() + i);
    return Tree<X>(std::move(t), std::move(below));
}
template <class X> Tree<X> dual() {
    static const Tree<X> d = []() {
        Tip<X> t;
        t.k = doubleHost;
        return Tree<X>(std::move(t));
    }();
    return d;
}
template <class X> Packet<X> up(int d, Packet<X> v = {}) {
    need(d >= 0);
    v.kids.insert(v.kids.begin(), d, dual<X>());
    return v;
}
template <class X> int countDelta(const Packet<X>& v) {
    int d = 0;
    while (d < len(v.kids) && v.kids[d].tip->k == doubleHost)
        ++d;
    return d;
}
template <class X> std::pair<int, Packet<X>> split(const Packet<X>& v) {
    int d = countDelta(v);
    return {d, Packet<X>{sub(v.kids, d), v.value}};
}
template <class T, class Fn> int lex(const V<T>& a, const V<T>& b, Fn f) {
    for (int i = 0; i < std::min(len(a), len(b)); ++i)
        if (int r = f(a[i], b[i]))
            return r;
    return len(a) - len(b);
}
template <class X> int packets(const Packet<X>& a, const Packet<X>& b);
template <class X> int tips(const Tip<X>& a, const Tip<X>& b);
template <class X> int trees(const Tree<X>& a, const Tree<X>& b) {
    if (a.tip != b.tip)
        if (int r = tips(*a.tip, *b.tip))
            return r;
    return packets(a.low, b.low);
}
template <class X> int packets(const Packet<X>& a, const Packet<X>& b) {
    if (int r = lex(a.kids, b.kids, trees<X>))
        return r;
    return cmp(a.value, b.value);
}
template <class X> int charges(const PriceList<X>& a, const PriceList<X>& b) {
    return lex(a, b, [](auto& u, auto& v) {
        return u.first != v.first ? u.first - v.first : packets(u.second, v.second);
    });
}
template <class X> int tips(const Tip<X>& a, const Tip<X>& b) {
    Frame frame;
    if (a.k != b.k)
        return cmp(a.k, b.k);
    if (a.k == doubleHost || a == b)
        return 0;
    if (a.k % 2) {
        if (int r = charges(a.charges, b.charges))
            return r;
        return lex(a.high, b.high, trees<X>);
    }
    // Interpret BOTH names in one ordered alphabet. Separate ranks would
    // lose the first unequal name across the two skeletons.
    auto names = a.weak + b.weak;
    std::sort(names.begin(), names.end(), [](auto& u, auto& v) { return packets(u, v) < 0; });
    names.erase(std::unique(names.begin(), names.end()), names.end());
    auto build = [&](auto& t) {
        Zones<X> g{t.body, {}};
        for (auto& item : t.weak) {
            int r = index(names, item) + 1;
            if constexpr (std::is_same_v<X, Y>)
                g.names.push_back({{}, Y(r, N(1))});
            else
                g.names.push_back({{}, BT(r)});
        }
        return install(g);
    };
    return cmp(build(a), build(b));
}

using YPacket = Packet<Y>;
using YTree = Tree<Y>;
using YTip = Tip<Y>;
using BPacket = Packet<BT>;
using BTree = Tree<BT>;
using BTip = Tip<BT>;
using FeesY = V<YPacket>;
using ChargesY = PriceList<Y>;
inline YPacket highest(int n) {
    need(n > 0);
    YTip t;
    t.k = (n - 1) * 2;
    t.body = {1, 2, 4};
    return {{YTree(std::move(t))}, {}};
}
inline A reindex(A h, const Ids& ids) {
    for (auto& [u, d] : h.path) {
        u = ids.at(u);
        need(u >= 0, "Undefined earlier name");
    }
    return h;
}
YPacket bill(const FeesY&);
FeesY contract(const YPacket& price);
V<BTree> readBT(const BT& input);
BT writeBT(const V<BTree>&);
V<YTree> readY(const Y& h);
Y writeY(const V<YTree>&);

} // namespace btbms::detail
