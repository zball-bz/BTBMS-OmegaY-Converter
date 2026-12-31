#include "native.hpp"
#include <cctype>
namespace btbms::detail {
namespace {
void moveSlots(Col& c, int from, int delta) {
    for (auto& s : c) {
        if (s.p >= from)
            s.p += delta;
        for (auto& col : s.h)
            moveSlots(col, from, delta);
    }
}
void tokenize(const BT& f, V<Token>& out, int depth) {
    for (const Col& c : f) {
        if (c.empty())
            out.push_back({2 * depth, 0, 0});
        for (int j = 0; j < len(c); ++j) {
            out.push_back({2 * depth + (j > 0), int(j == 0), c[j].p});
            if (!c[j].h.empty())
                tokenize(c[j].h, out, depth + 1);
        }
        if (len(out) > MaxAtoms)
            too_big();
    }
}
BT truncate(const BT& f, int& n) {
    BT v;
    for (auto& c : f) {
        if (!n)
            break;
        Col row;
        if (c.empty())
            --n;
        for (auto& s : c) {
            if (!n)
                break;
            --n;
            row.push_back({s.p, truncate(s.h, n)});
        }
        v.push_back(std::move(row));
    }
    return v;
}

// Read at most the requested prefix of the next fundamental sequence. Positions
// are offsets into the compact word. This is the streaming check in low/stream_bt.py.
struct Prefix {
    struct Column {
        int depth, start;
        Ids slots;
    };
    V<Token> word;
    V<Column> stack;
    Ids last;
    // A pending upper bound is either the original finite word, or a periodic
    // copy of a slice of the prefix. Do not materialize arbitrarily long branches.
    V<Token> initial = tokens(limitBT);
    int k = 0, start = 0, stop = 0, block = 0, step = 0, width = 0, pivot = 0, firstToken = -1;
    void push(Token tok) {
        int d = tok[0] / 2;
        if (len(last) > d + 1) {
            last.resize(d + 1);
            stack.resize(last.back() + 1);
        }
        if (tok[0] % 2) {
            need(!stack.empty());
            stack.back().slots.push_back(len(word));
        } else {
            if (len(last) == d)
                last.push_back(len(stack));
            else
                last.back() = len(stack);
            stack.push_back({d, len(word), tok[1] ? Ids{len(word)} : Ids{}});
        }
        word.push_back(tok);
    }
    std::optional<Token> next() {
        work.spend();
        if (!block) {
            if (k >= len(initial))
                return {};
            return initial[k++];
        }
        if (k == stop) {
            ++block;
            k = start;
        }
        auto [m, f, p] = word.at(k);
        if ((f || m % 2) && p >= pivot)
            p += width * block;
        if (k == start && firstToken >= 0) {
            m = firstToken;
            f = 0;
        }
        ++k;
        return Token{m + step * block, f, p};
    }
    int compareSlot(int i, int endi, int x, int j, int endj, int z) const {
        int dx = word[i][0] / 2 * 2, dz = word[j][0] / 2 * 2;
        ++i;
        ++j;
        for (; i < endi && j < endj; ++i, ++j) {
            auto [m, f, p] = word[i];
            auto [n, g, q] = word[j];
            if (m - dx != n - dz)
                return m - dx - n + dz;
            if (f != g)
                return f - g;
            if (f || m % 2) {
                if ((p < x) != (q < z))
                    return p >= x ? 1 : -1;
                int ret = p < x ? p - q : p - x - q + z;
                if (ret)
                    return ret;
            }
        }
        return endi - i - endj + j;
    }
    bool lower(Token tok) {
        auto [m, first, x] = tok;
        if (!first && !(m % 2))
            return false;
        int d = m / 2;
        int col = d < len(last) ? last[d] : len(stack) - 1;
        int z = col + first;
        if (x < 0 || x >= len(stack))
            return false;
        auto& source = stack[x];
        auto& r = source.slots;
        stop = len(word);
        block = 1;
        pivot = x;
        firstToken = -1;
        if (d && first && last.at(d - 1) == x) {
            if (r.empty())
                return false;
            k = start = r.back();
            step = width = 0;
            firstToken = 2 * d - 1;
            return true;
        }
        Ids empty;
        auto& q = first ? empty : stack.at(z).slots;
        int end = stop;
        if (x + 1 <= col && stack[x + 1].depth == source.depth)
            end = stack[x + 1].start;
        int i = 0, j = 0;
        while (i < len(r) && j < len(q)) {
            int diff = compareSlot(r[i], i + 1 < len(r) ? r[i + 1] : end, x, q[j],
                                   j + 1 < len(q) ? q[j + 1] : stop, z);
            i += diff <= 0;
            j += diff >= 0;
        }
        start = i < len(r) ? r[i] : q.empty() && r.empty() ? source.start : end;
        if (start >= stop)
            return false;
        if (!q.empty() && i < len(r))
            firstToken = 2 * source.depth + 1;
        step = 2 * (d - source.depth);
        width = z - x;
        k = start;
        return true;
    }
};
bool space(char c) {
    return std::isspace(static_cast<unsigned char>(c)) != 0;
}
} // namespace
BT remap(BT t, int from, int delta) {
    if (delta)
        for (auto& c : t)
            moveSlots(c, from, delta);
    return t;
}
Col remap(Col t, int from, int delta) {
    if (delta)
        moveSlots(t, from, delta);
    return t;
}
V<Token> tokens(const BT& t) {
    V<Token> v;
    tokenize(t, v, 0);
    return v;
}
int atoms(const BT& t) {
    return len(tokens(t));
}
BT prefix(const BT& t, int n) {
    return truncate(t, n);
}
bool standard(const BT& f) {
    if (f >= limitBT)
        return false;
    Prefix t;
    for (auto tok : tokens(f)) {
        auto a = t.next();
        while (a && tok < *a) {
            if (!t.lower(*a))
                return false;
            a = t.next();
        }
        if (!a || *a != tok)
            return false;
        t.push(tok);
    }
    return true;
}
std::string clean(std::string_view input) {
    if (input.size() > 1024 * 1024)
        too_big();
    std::string s;
    static const std::map<std::string_view, char> replacements{{"，", ','}, {"（", '('}, {"）", ')'},
                                                               {"　", ' '}, {"【", '['}, {"】", ']'},
                                                               {"［", '['}, {"］", ']'}, {"、", ','}};
    for (size_t i = 0; i < input.size();) {
        if (static_cast<unsigned char>(input[i]) >= 128) {
            auto it = replacements.find(input.substr(i, 3));
            if (it != replacements.end()) {
                s += it->second;
                i += 3;
                continue;
            }
        }
        s += input[i++];
    }
    size_t i = 0;
    while (i < s.size() && space(s[i]))
        ++i;
    while (s.size() > i && space(s.back()))
        s.pop_back();
    return s.substr(i);
}
Y parseY(std::string_view t) {
    auto s = clean(t);
    if (s.empty() || s == "∅" || s == "[]" || s == "()")
        return {};
    if ((s.front() == '[' && s.back() == ']') || (s.front() == '(' && s.back() == ')'))
        s = s.substr(1, s.size() - 2);
    size_t i = 0;
    auto skip = [&]() {
        while (i < s.size() && space(s[i]))
            ++i;
    };
    Y y;
    skip();
    for (;;) {
        size_t begin = i;
        N v = 0;
        while (i < s.size() && s[i] >= '0' && s[i] <= '9') {
            if (i - begin >= MaxDigits)
                too_big();
            v = v * 10 + int(s[i++] - '0');
        }
        valid(i > begin, "Y_NUMBER@" + std::to_string(i + 1));
        valid(v > 0, "Y_POSITIVE@" + std::to_string(len(y) + 1));
        if (y.empty())
            valid(v == 1, "Y_FIRST");
        if (len(y) >= 65536)
            too_big();
        y.push_back(std::move(v));
        begin = i;
        skip();
        if (i == s.size())
            break;
        if (s[i] == ',') {
            ++i;
            skip();
        } else
            valid(i > begin, "Y_NUMBER@" + std::to_string(i + 1));
    }
    return y;
}
std::string printBT(const BT& t) {
    if (t.empty())
        return "∅";
    std::string out;
    for (auto& c : t) {
        out += '(';
        if (c.empty())
            out += '0';
        for (int i = 0; i < len(c); ++i) {
            if (i)
                out += ',';
            out += std::to_string(c[i].p + 1);
            if (!c[i].h.empty())
                out += '^' + printBT(c[i].h);
        }
        out += ')';
    }
    return out;
}
std::string printY(const Y& y) {
    if (y.empty())
        return "∅";
    std::string s;
    for (auto& x : y) {
        if (!s.empty())
            s += ',';
        auto digit = x.str();
        if (digit.size() > MaxDigits || s.size() + digit.size() > 1024 * 1024)
            too_big();
        s += digit;
    }
    return s;
}

A moved(A h, int a, int delta) {
    for (auto& [p, d] : h.path)
        if (p >= a)
            p += delta;
    return h;
}
A extend(A h, int u, N d) {
    need(d >= 0 && (h.empty() || (h.root() < u && h.degree() > d)), "Invalid address extension");
    h.path.emplace_back(u, std::move(d));
    return h;
}
A low_event(A h, int q) {
    if (q > h.root())
        return extend(std::move(h), q, 0);
    h.path.back() = {q, 0};
    return h;
}
A high_event(A h, int d) {
    if (len(h.path) > 1 && d == h.path[h.path.size() - 2].second)
        h.path.pop_back();
    else
        h.path.back().second = d;
    return h;
}
int last_parent(const Row& c) {
    int i = len(c) - 1;
    while (i >= 0 && c[i].empty())
        --i;
    return i;
}
int bad_root(const Row& c) {
    int a = -1;
    for (int i = 0; i < len(c); ++i)
        if (!c[i].empty() && (a < 0 || c[a] <= c[i]))
            a = i;
    return a;
}

Profile::Profile(const Profiles& prev, const Row& c, const N& v) : i(len(c)), value(v) {
    need(i == len(prev), "Non-contiguous profile");
    std::map<A, N> losses;
    for (int j = 0; j < i; ++j) {
        const auto& h = c[j];
        if (h.empty())
            continue;
        const auto& q = prev[j];
        auto k = std::upper_bound(q.available.begin(), q.available.end(), h) - q.available.begin();
        work.spend(k + 1);
        for (int p = 0; p < k; ++p)
            losses[q.available[p]] += p ? q.sums[p] - q.sums[p - 1] : q.sums[p];
        if (h.path.front().first == j) {
            int d = h.d();
            for (int r = 0; r <= d; ++r)
                losses[A(j, r)] += 1;
        }
    }
    N left = v, total = 0;
    for (const auto& [a, loss] : losses) {
        // Count simultaneous profiles, not the sum of all prior temporary
        // projections. Successive repackings can each reuse the same memory.
        if (len(available) > 450000 || work.rows + a.d() > 1850000)
            too_big();
        for (int d = 0; d < a.d(); ++d) {
            available.push_back(extend(a, i, d));
            sums.push_back(total += left);
        }
        left -= loss;
        available.push_back(a);
        sums.push_back(total += left);
        work.rows += 1 + a.d();
    }
    need(left == 1, "Inconsistent column masses");
}
A Profile::floor(const A& h, bool strict) const {
    if (h.empty() || h.path[0].first > i)
        return h;
    if (h.path[0].first == i) {
        N d = h.path[0].second - (strict || h.path.size() > 1);
        if (d >= 0)
            return A(i, d);
    }
    auto k = strict ? std::lower_bound(available.begin(), available.end(), h)
                    : std::upper_bound(available.begin(), available.end(), h);
    return k == available.begin() ? A{} : *std::prev(k);
}
std::pair<A, N> Profile::charge(const N& n) const {
    auto it = std::lower_bound(sums.begin(), sums.end(), n);
    if (it == sums.end())
        return {A(i, n - (sums.empty() ? N(0) : sums.back()) - 1), n};
    return {available[it - sums.begin()], *it};
}
N Profile::mass(const A& h) const {
    if (h.empty())
        return 0;
    if (h.path[0].first == i) {
        need(len(h.path) == 1);
        return (sums.empty() ? N(0) : sums.back()) + h.degree() + 1;
    }
    auto k = std::lower_bound(available.begin(), available.end(), h);
    need(k != available.end() && *k == h, "Unavailable address");
    return sums[k - available.begin()];
}
Row read_row(const Profiles& p, N v) {
    Row c(p.size());
    for (int j = len(p) - 1; j >= 0; --j)
        if (v > p[j].value) {
            auto [a, m] = p[j].charge(v - p[j].value);
            c[j] = std::move(a);
            v -= m;
        }
    valid(v == 1, "Y_INVALID");
    return c;
}
N save_row(const Profiles& p, const Row& c) {
    need(len(p) == len(c), "Wrong number of ancestor positions");
    N v = 1;
    for (int i = 0; i < len(c); ++i)
        if (!c[i].empty())
            v += p[i].mass(c[i]);
    return v;
}
Row copy_row(const Profiles& p, const Table& a, const Row& old, int source, int delta) {
    int z = source + delta;
    A b = moved(old.at(source), source, delta);
    Row c = take(old, source);
    for (int j = source; j < z; ++j)
        c.push_back(std::min(a.at(z)[j], p[j].floor(b)));
    for (int j = source; j < len(old); ++j)
        c.push_back(moved(old[j], source, delta));
    return c;
}
ContextY::ContextY(const Y& y, bool check, bool all) {
    if (len(y) > MaxLength)
        too_big();
    work.spend(1LL * len(y) * len(y));
    int x = 0, w = 1;
    p.reserve(y.size());
    a.reserve(y.size());
    for (int i = 0; i < len(y); ++i) {
        auto c = read_row(p, y[i]);
        if (check && i) {
            bool renew = i == 1;
            if (!renew) {
                int f = x + 1 + (i - x - 1) % w;
                Row bound = copy_row(p, a, a[f], x, i - f);
                valid(!std::lexicographical_compare(bound.rbegin(), bound.rend(), c.rbegin(), c.rend()),
                      "Y_BOUND@" + std::to_string(i + 1));
                renew = c != bound;
            }
            if (renew && i + 1 < len(y)) {
                x = bad_root(read_row(p, y[i] + 1));
                w = i - x;
                need(x >= 0 && w > 0);
            }
        }
        a.push_back(std::move(c));
        if (all || i + 1 < len(y))
            p.emplace_back(p, a.back(), y[i]);
    }
}
V<Events> ContextY::events() const {
    need(a.size() == p.size());
    V<Events> out;
    for (int i = 0; i < len(a); ++i) {
        Events v;
        for (auto& h : p[i].available)
            if (h.root() < i) {
                int j = i - 1;
                while (j >= 0 && (a[i][j] < h || p[j].floor(h) != h))
                    --j;
                need(j >= 0, "No emitter");
                v.emplace_back(h, j);
            }
        out.push_back(std::move(v));
    }
    return out;
}
Y decode(const Table& a) {
    Profiles p;
    Y y;
    p.reserve(a.size());
    for (int i = 0; i < len(a); ++i) {
        y.push_back(save_row(p, a[i]));
        if (i + 1 < len(a))
            p.emplace_back(p, a[i], y.back());
    }
    return y;
}
Records record(const Table& a) {
    Records out;
    for (auto& row : a) {
        auto& r = out.emplace_back();
        for (int j = len(row) - 1; j >= 0; --j)
            if (!row[j].empty() && (r.empty() || row[j] > r.back().second))
                r.emplace_back(j, row[j]);
    }
    return out;
}
Table fill(const Records& r) {
    Profiles p;
    p.reserve(r.size());
    Table a;
    for (int i = 0; i < len(r); ++i) {
        Row c(i);
        for (auto& [j, h] : r[i]) {
            c.at(j) = h;
            for (int k = 0; k < j; ++k)
                c[k] = std::max(c[k], std::min(a[j][k], p[k].floor(h)));
        }
        a.push_back(c);
        if (i + 1 < len(r))
            p.emplace_back(p, c, save_row(p, c));
    }
    return a;
}
} // namespace btbms::detail
