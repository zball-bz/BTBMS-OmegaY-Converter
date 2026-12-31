#include "arithmetic.hpp"
namespace btbms::detail {
using CY = Expr<Y>;
using CB = Expr<BT>;
V<Y> chunks(const Y& t, const N& cut, int offset) {
    V<Y> out;
    int i = find_ix(t, cut, offset);
    while (i < len(t)) {
        int j = find_ix(t, cut, i + 1);
        out.push_back(sub(t, i, j));
        i = j;
    }
    return out;
}

// External Y arithmetic using the cut at 2 followed by the cut at 3.
// See experimental/OUTER_ARITHMETIC.md.
static Y primitive(const Y& t) {
    if (len(t) == 2)
        return t;
    ContextY ctx(t);
    Table a(1);
    for (int j = 2; j < len(t); ++j) {
        auto& c = ctx.a[j];
        if (t[j] <= 4)
            return decode(a) + sub(t, 1);
        int p = last_parent(c);
        need(p > 0, "Strong word lost its parent");
        if (c[p] == L) {
            auto u = decode(a);
            u.push_back(u.at(p - 1) + 1);
            if (j + 1 == len(t) && t[j] == t[p] + 1)
                return u;
            return u + sub(t, 1);
        }
        auto& v = a.emplace_back();
        for (int r = 1; r < j; ++r)
            v.push_back(moved(c[r], 1, -1));
    }
    Y v = decode(a);
    if (maximum(ctx.a.back()) <= B)
        append(v, sub(t, 1));
    return v;
}
Y crown(const Y& t) {
    if (t.size() <= 1)
        return t;
    int j = find_ix(t, N(2), 2);
    return primitive(take(t, j)) + sub(t, j);
}
// The final row is the moved predecessor raised by one unit, not the
// direct image of the original last digit.
Y strong(const Y& e) {
    int j = find_ix(e, N(2));
    if (j < len(e) || len(e) <= 1)
        return Y{1} + sub(e, j);
    auto u = e;
    --u.back();
    auto ctx = ContextY(u);
    Table a{{}, {L}};
    for (int i = 1; i < len(e); ++i) {
        auto& row = a.emplace_back();
        row.push_back(std::min(L, ctx.a[i][0]));
        for (auto& h : ctx.a[i])
            row.push_back(moved(h, 0, 1));
    }
    Y v = decode(a);
    ++v.back();
    return v;
}
static CY plus(const CY& a, const CY& b) {
    return CY::normal(a.parts() + b.parts());
}
CY thinLog(const Y& t) {
    Frame frame;
    V<CY> terms;
    for (auto& b : chunks(t, 2)) {
        int h = find_ix(b, N(3));
        CY a = h == 1 ? CY{} : CY::leaf(primitive(Y{1} + take(b, h)));
        Y u{1};
        for (int i = h; i < len(b); ++i)
            u.push_back(b[i] - 1);
        terms.push_back(plus(a, thinLog(u)));
    }
    return CY::normal(terms);
}
CY cnf(const Y& v) {
    V<CY> out;
    for (auto& x : chunks(v, 1)) {
        int j = find_ix(x, N(2));
        CY a = j == 1 ? CY{} : CY::leaf(take(x, j));
        out.push_back(plus(a, thinLog(Y{1} + sub(x, j))));
    }
    return CY::normal(out);
}
Y thin(const CY& v) {
    Frame frame;
    Y out{1};
    for (auto& a : v.parts()) {
        Y mx = a.top();
        auto b = a;
        if (mx.empty())
            out.push_back(2);
        else {
            append(out, sub(strong(mx), 1));
            auto xs = a.parts();
            if (xs.front().atom == mx)
                b = CY::normal(sub(xs, 1));
        }
        for (auto& val : sub(thin(b), 1))
            out.push_back(val + 1);
        if (len(out) > MaxLength)
            too_big();
    }
    return out;
}
Y expand(const CY& v) {
    if (v.atom)
        return *v.atom;
    Y result;
    for (auto& t : v.terms)
        append(result, t.atom ? *t.atom : crown(thin(t)));
    return result;
}
static V<BT> components(const BT& v) {
    V<BT> a;
    for (int j = 0; j < len(v);) {
        int k = find_ix(v, Col{}, j + 1);
        a.push_back(remap(sub(v, j, k), 0, -j));
        j = k;
    }
    return a;
}
static BT combine(const V<BT>& a, int start = 0) {
    BT t;
    for (int j = start; j < len(a); ++j)
        append(t, remap(a[j], 0, len(t)));
    return t;
}
static std::pair<BT, BT> separate(const BT& t) {
    int j = find_ix(t, lowRoot);
    BT v;
    for (int i = j; i < len(t); ++i)
        v.push_back(t[i] == lowRoot ? Col{} : remap(t[i], 0, -j));
    return {take(t, j), v};
}
CB cnf(const BT& v) {
    Frame frame;
    V<CB> out;
    for (auto& t : components(v)) {
        auto [a, x] = separate(t);
        if (a != rootBT) {
            auto xs = components(x);
            if (xs.empty() || a >= xs[0])
                xs.insert(xs.begin(), a);
            x = combine(xs);
        }
        if (x == t)
            out.push_back(CB::leaf(t));
        else {
            need(x < t);
            out.push_back(cnf(x));
        }
    }
    return CB::number(std::move(out));
}
static BT power(const BT& v) {
    if (v.empty())
        return rootBT;
    auto xs = components(v);
    auto a = separate(xs[0]).first;
    BT t = a != rootBT && xs[0] == a ? combine(xs, 1) : v;
    int size = len(a);
    for (auto& c : t)
        a.push_back(c.empty() ? lowRoot : remap(c, 0, size));
    return a;
}
BT expand(const CB& a) {
    Frame frame;
    if (a.atom)
        return *a.atom;
    V<BT> terms;
    for (auto& x : a.terms)
        terms.push_back(x.atom ? *x.atom : power(expand(x)));
    return combine(terms);
}
int finiteIndex(const BT& e) {
    need(len(e) >= 2 && std::all_of(e.begin() + 1, e.end(), [](auto& c) { return c == doubleRoot; }),
         "Infinite BT index");
    return len(e) - 2;
}
int finiteIndex(const Y& e) {
    need(len(e) >= 3 && std::all_of(e.begin() + 2, e.end(), [](auto& v) { return v == 4; }),
         "Infinite Y index");
    return len(e) - 3;
}
} // namespace btbms::detail
