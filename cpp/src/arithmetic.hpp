#pragma once
#include "native.hpp"

namespace btbms::detail {
// Cantor normal form, with epsilon components represented by single leaves.
// A leaf e also denotes the one-term sum omega^e.
template <class T> struct Expr {
    std::optional<T> atom;
    V<Expr> terms;
    static Expr leaf(T t) { return {std::move(t), {}}; }
    static Expr number(V<Expr> x) {
        if (x.size() == 1 && x[0].atom)
            return std::move(x[0]);
        return {{}, std::move(x)};
    }
    bool empty() const { return !atom && terms.empty(); }
    V<Expr> parts() const { return atom ? V<Expr>{*this} : terms; }
    T top(T initial = {}) const {
        if (atom)
            return std::max(initial, *atom);
        for (auto& a : terms)
            initial = a.top(initial);
        return initial;
    }
    void leaves(std::set<T>& dst) const {
        if (atom)
            dst.insert(*atom);
        for (auto& a : terms)
            a.leaves(dst);
    }
    template <class U, class Fn> Expr<U> map(const Fn& fn) const {
        if (atom)
            return Expr<U>::leaf(fn(*atom));
        Expr<U> ans;
        for (auto& a : terms)
            ans.terms.push_back(a.template map<U>(fn));
        return ans;
    }
    int compare(const Expr& b) const {
        if (atom && b.atom)
            return cmp(*atom, *b.atom);
        const auto n = atom ? 1 : len(terms), m = b.atom ? 1 : len(b.terms);
        for (int i = 0; i < std::min(n, m); i++) {
            int r = (atom ? *this : terms[i]).compare(b.atom ? b : b.terms[i]);
            if (r)
                return r;
        }
        return n - m;
    }
    bool operator==(const Expr&) const = default;
    static Expr normal(const V<Expr>& values) {
        V<Expr> out;
        for (auto& t : values) {
            while (!out.empty() && out.back().compare(t) < 0)
                out.pop_back();
            out.push_back(t);
        }
        return number(std::move(out));
    }
};
using Label = Expr<int>;
template <class T> struct Node {
    T head;
    V<Node<T>> kids;
    T exponent;
};
Y crown(const Y&);
Y strong(const Y&);
Y thin(const Expr<Y>&);
Expr<Y> thinLog(const Y&);
Expr<Y> cnf(const Y&);
Expr<BT> cnf(const BT&);
Y expand(const Expr<Y>&);
BT expand(const Expr<BT>&);

template <class T> T epsilon(int i) {
    need(i >= 0);
    if constexpr (std::is_same_v<T, Y>)
        return baseY + Y(i + 1, N(4));
    else
        return rootBT + BT(i + 1, doubleRoot);
}
int finiteIndex(const BT&);
int finiteIndex(const Y&);
template <class T> Label labels(const T& t) {
    return cnf(t).template map<int>([](const T& e) { return finiteIndex(e); });
}
template <class T> T buildLabel(const Label& a) {
    return expand(a.template map<T>([](int i) { return epsilon<T>(i); }));
}

V<Y> chunks(const Y&, const N& cut, int offset = 0);
V<Y> letters(const Y&);
V<BT> letters(const BT&);
Y joinLetters(const V<Y>&);
BT joinLetters(const V<BT>&);
Node<Y> tree(const Y&);
Node<BT> tree(const BT&);
BT pack(const Node<BT>&);
Y pack(const Node<Y>&);
V<Y> raisedLetters(const Y&);
Y raisedRestore(const V<Y>&);
N owner(const Y&, int i);
bool stable(const Y&);
bool stable(const BT&);
} // namespace btbms::detail
