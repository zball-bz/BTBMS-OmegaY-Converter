#pragma once
#include <algorithm>
#include <array>
#include <boost/multiprecision/cpp_int.hpp>
#include <cassert>
#include <compare>
#include <cstdint>
#include <functional>
#include <iterator>
#include <limits>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>
#include <string_view>
#include <tuple>
#include <type_traits>
#include <utility>
#include <vector>

namespace btbms::detail {
using N = boost::multiprecision::number<boost::multiprecision::cpp_int_backend<>,
                                        boost::multiprecision::et_off>;
template <class T> using V = std::vector<T>;
using Ids = V<int>;
using Y = V<N>;

inline void need(bool ok, const char* msg = "Internal conversion invariant failed") {
    if (!ok)
        throw std::logic_error(msg);
}
inline void valid(bool ok, const std::string& msg) {
    if (!ok)
        throw std::invalid_argument(msg);
}
[[noreturn]] inline void too_big() {
    throw std::length_error("RESOURCE_LIMIT");
}

// Protect the worker even when a short input asks for an exponentially long word.
struct Work {
    long long left = 300'000'000, rows = 0;
    int depth = 0;
    void spend(long long n = 1) {
        if ((left -= n) < 0)
            too_big();
    }
};
inline thread_local Work work;
struct Frame {
    Frame() {
        work.spend();
        if (++work.depth > 320)
            too_big();
    }
    ~Frame() { --work.depth; }
    Frame(const Frame&) = delete;
};
constexpr int MaxLength = 4096;
constexpr int MaxAtoms = 120000;
constexpr int MaxDigits = 8192;
constexpr int Ref = 1 << 26;
inline int small(const N& v, int upper = MaxAtoms) {
    if (v < 0 || v > upper)
        too_big();
    return v.convert_to<int>();
}
template <class T> int len(const T& a) {
    return static_cast<int>(a.size());
}
template <class T> auto sub(const T& v, int i, int j = std::numeric_limits<int>::max()) {
    i = std::clamp(i, 0, len(v));
    j = std::clamp(j, i, len(v));
    return V<typename T::value_type>(v.begin() + i, v.begin() + j);
}
template <class T> auto take(const T& v, int j) {
    return sub(v, 0, j);
}
template <class T> void append(V<T>& a, const V<T>& b) {
    a.insert(a.end(), b.begin(), b.end());
}
template <class T> V<T> operator+(V<T> a, const V<T>& b) {
    append(a, b);
    return a;
}
template <class T, class U> int find_ix(const T& v, const U& x, int from = 0) {
    return int(std::find(v.begin() + std::min(from, len(v)), v.end(), x) - v.begin());
}
template <class T, class U> int index(const T& v, const U& x) {
    int i = find_ix(v, x);
    need(i < len(v), "Missing ancestor");
    return i;
}
template <class T> int cmp(const T& a, const T& b) {
    return (b < a) - (a < b);
}
template <class T> bool starts(const V<T>& v, const V<T>& pre) {
    return len(v) >= len(pre) && std::equal(pre.begin(), pre.end(), v.begin());
}
template <class T> T maximum(const V<T>& a, T d = {}) {
    return a.empty() ? d : *std::max_element(a.begin(), a.end());
}

struct Slot;
using Col = V<Slot>;
using BT = V<Col>;
struct Slot {
    int p;
    BT h;
    bool operator==(const Slot&) const;
    std::strong_ordering operator<=>(const Slot&) const;
};
inline bool Slot::operator==(const Slot& b) const {
    return p == b.p && h == b.h;
}
inline std::strong_ordering Slot::operator<=>(const Slot& b) const {
    if (auto ord = p <=> b.p; ord != 0)
        return ord;
    return h <=> b.h;
}
inline Col bare(int p) {
    return {{p, {}}};
}
inline Col bare(int p, int q) {
    return {{p, {}}, {q, {}}};
}
inline Col bare(int p, int q, int r) {
    return {{p, {}}, {q, {}}, {r, {}}};
}
inline const BT rootBT{Col{}};
inline const Col doubleRoot = bare(0, 0);
inline const Col lowRoot = bare(0);
inline const BT limitBT{Col{}, Col{{0, BT{bare(1, 1), bare(2)}}}};
inline const Y baseY{1, 2};
int atoms(const BT&);
BT remap(BT, int from, int delta);
Col remap(Col, int from, int delta);
inline BT key(BT h, int x) {
    return remap(std::move(h), x, Ref - x);
}
inline Col key(Col c, int x) {
    return remap(std::move(c), x, Ref - x);
}
inline BT mount(BT h, int x) {
    return remap(std::move(h), Ref, x - Ref);
}
using Token = std::array<int, 3>;
V<Token> tokens(const BT&);
BT prefix(const BT&, int count);
bool standard(const BT& t);
std::string printBT(const BT& t);
std::string printY(const Y& t);
Y parseY(std::string_view t);
std::string clean(std::string_view input);

struct A {
    using Step = std::pair<int, N>;
    V<Step> path;
    A() = default;
    A(int u, N d) : path{{u, std::move(d)}} {}
    bool empty() const { return path.empty(); }
    int root() const {
        need(!empty(), "Missing address root");
        return path.back().first;
    }
    const N& degree() const {
        need(!empty(), "Missing address degree");
        return path.back().second;
    }
    int d() const { return small(degree()); }
    bool operator==(const A&) const = default;
    // The empty address is bottom. A nonempty proper extension sorts BEFORE its prefix.
    bool operator<(const A& b) const {
        if (empty() || b.empty())
            return empty() && !b.empty();
        auto i = path.begin(), j = b.path.begin();
        for (; i != path.end() && j != b.path.end(); ++i, ++j)
            if (*i != *j)
                return *i < *j;
        return i != path.end();
    }
    bool operator>(const A& b) const { return b < *this; }
    bool operator<=(const A& b) const { return !(b < *this); }
    bool operator>=(const A& b) const { return !(*this < b); }
};
inline const A L(0, 0), B(1, 0), P(2, 0);
using Row = V<A>;
using Table = V<Row>;
using Events = V<std::pair<A, int>>;
using Records = V<V<std::pair<int, A>>>;
A moved(A h, int a, int delta);
A extend(A h, int q, N d);
A low_event(A h, int q);
A high_event(A h, int d);
int last_parent(const Row& c);
int bad_root(const Row& c);
struct Profile {
    int i;
    N value;
    Row available;
    Y sums;
    Profile(const V<Profile>&, const Row&, const N&);
    Profile(const Profile&) = delete;
    Profile(Profile&&) noexcept = default;
    ~Profile() { work.rows -= len(available); }
    A floor(const A&, bool strict = false) const;
    std::pair<A, N> charge(const N&) const;
    N mass(const A&) const;
};
using Profiles = V<Profile>;
Row read_row(const Profiles&, N value);
N save_row(const Profiles&, const Row&);
Row copy_row(const Profiles&, const Table&, const Row&, int a, int delta);
struct ContextY {
    Table a;
    Profiles p;
    explicit ContextY(const Y&, bool check = false, bool all = false);
    V<Events> events() const;
};
Y decode(const Table&);
Records record(const Table&);
Table fill(const Records&);

inline int ystop(const Y& y, int i, const N& m) {
    while (i < len(y) && y[i] > m)
        ++i;
    return i;
}
inline int bend(const BT& f, int i, int m) {
    while (i < len(f) && !f[i].empty() && f[i][0].p >= m)
        ++i;
    return i;
}
} // namespace btbms::detail
