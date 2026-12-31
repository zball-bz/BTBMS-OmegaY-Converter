#pragma once
#include "native.hpp"
namespace btbms::detail {
// The jth preorder slot has level n + (nonempty tail). Its n repeated
// double-host columns are omitted in shape. All parent indices in shape
// refer to the retained positions only, including in nested heights.
struct Tiers {
    BT shape;
    Y levels;
    bool operator==(const Tiers&) const = default;
    static Tiers parse(std::string_view);
    static Tiers of(const BT&);
    BT materialize() const;
    N size() const;
    std::string format() const;
};

// A compressed representation retains adjacency of levels, with 0 and 1 fixed.
struct Gaps {
    std::map<N, N> image;
    V<std::pair<N, N>> cuts;
    explicit Gaps(std::set<N> used, bool bt);
    N expand(const N& x) const;
};
std::set<N> levels(const Records&);
void relabel(Records&, const std::function<N(const N&)>&);
void relabel(Tiers&, const std::function<N(const N&)>&);
Records read_records(const Y&);
Y write_records(const Records&);
} // namespace btbms::detail
