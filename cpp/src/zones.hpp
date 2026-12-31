#pragma once
#include "arithmetic.hpp"
namespace btbms::detail {
// Retained columns use nonnegative indices. A whole weak zone occupies
// one placeholder (negative Y owner or -(BT parent+1)). The names stay in
// preorder and can be replaced independently of the skeleton.
template <class X> struct Layer {
    V<X> kids;
    X value;
};
template <class X> struct Zones {
    X body;
    V<Layer<X>> names;
};
Zones<BT> extractZones(const BT& t, bool promotion = false);
Zones<Y> extractZones(const Y& t, bool promotion = false);
BT install(const Zones<BT>& t, bool promotion = false);
Y install(const Zones<Y>& t, bool promotion = false);
template <class X> struct Lift {
    V<X> word, old, high;
};
template <class X> Lift<X> promote(const X& h);
template <class X> X demote(const Lift<X>& lift);
template <class X> X rename(const X& h, const std::map<X, X>& mapping);
template <class X> V<X> supportLeaves(const X& h);

Label step(int index, const V<Label>& children, const Label& tail);
template <class X> X fullHead(const X& h) {
    if constexpr (std::is_same_v<X, Y>)
        return baseY + h;
    else
        return rootBT + h;
}
template <class X> X dropBase(const X& h) {
    return sub(h, std::is_same_v<X, Y> ? 2 : 1);
}
} // namespace btbms::detail
