// Three transformations on BT tables. The order in which a root and its
// attachments are visited is part of the algorithm (PROOF §§5–6).
#include "physical.hpp"

namespace btbms::detail {
namespace {
using Price = BT; // relative parent indices use the interval [Ref,2*Ref)
using Fees = V<Price>;
using Paths = V<unsigned char>;
const Fees baseFee(2), single(1);
const Col delta = bare(Ref, Ref);
enum class Phase { top, protect, low };
struct Mark {
    Fees fee;
    Col tail;
};
struct Line {
    Fees grade;
    std::optional<Mark> mark;
};

void pay(Fees& w, Price h) {
    while (!w.empty() && w.back() < h)
        w.pop_back();
    w.push_back(std::move(h));
}
Fees grade(const Col& c, int z, int parent = -1) {
    Fees w;
    for (auto& s : c) {
        if (parent >= 0 && s.p != parent)
            break;
        pay(w, key(s.h, z));
    }
    return w;
}
int degree(const Price& f) {
    int i = 0;
    while (i < len(f) && f[i] == delta)
        ++i;
    return i;
}
bool pure(const Price& f) {
    return !f.empty() && degree(f) == len(f);
}
Price K(int q, int d) {
    need(d >= 0);
    Price r(d, delta);
    r.push_back(bare(Ref, q));
    return r;
}
bool earlier(const Price& h, int q) {
    int d = degree(h);
    return d == len(h) || len(h[d]) < 2 || h[d][1].p < q;
}
bool early(const Fees& w, int q) {
    return std::all_of(w.begin(), w.end(), [&](auto& h) { return earlier(h, q); });
}
bool fine(int p, const Fees& w) {
    for (int i = 0; i < len(w); ++i) {
        auto& h = w[i];
        if (earlier(h, p))
            continue;
        if (h > K(p, degree(h)))
            return true;
        int n = len(w) - i - 1;
        return n > 1 || (n == 1 && !pure(w.back()));
    }
    return false;
}
Col relative(Col c, int z) {
    for (auto& s : c)
        s.h = key(std::move(s.h), z);
    return c;
}
Line line(const Col& c, int z) {
    if (c.empty())
        return {baseFee, {}};
    Line r;
    for (int i = 0; i < len(c); ++i) {
        pay(r.grade, key(c[i].h, z));
        if (!r.mark && fine(c[i].p, r.grade))
            r.mark = Mark{r.grade, relative(sub(c, i + 1), z)};
    }
    return r;
}
std::optional<Col> port(const Col& c, int z, const Fees& s) {
    if (s <= baseFee)
        return {};
    Fees w;
    for (int i = 0; i < len(c); ++i) {
        pay(w, key(c[i].h, z));
        if (w == s)
            return {};
        if (w > s) {
            if (fine(c[i].p, s))
                return relative(sub(c, i), z);
            return {};
        }
    }
    return Col{};
}
Fees pureTop(const BT& t, int i, int q, const Line& r) {
    if (r.mark || i + 1 == len(t) || t[i + 1].empty() || t[i + 1][0].p != q)
        return {};
    auto h = grade(t[i + 1], q + 1, q);
    if (h <= r.grade)
        return {};
    int j = 0;
    while (j < len(r.grade) && j < len(h) && r.grade[j] == h[j])
        ++j;
    if (pure(h[j]) && h.front() == h[j]) {
        Fees v = r.grade;
        pay(v, h[j]);
        return v;
    }
    return {};
}
void addPath(Paths& a, const Col& c) {
    bool active = false;
    for (int i = 0; i < len(c); ++i)
        if (!c[i].h.empty() || i == 2) {
            active = a.at(c[i].p);
            break;
        }
    a.push_back(active);
}
Col target(const Fees& s, const Col& R, int q, int y, bool minimum = false) {
    Col out;
    for (auto& h : s)
        out.push_back({q, mount(h, y)});
    for (auto& e : R)
        out.push_back({e.p, mount(e.h, y)});
    if (minimum && !R.empty() && pure(R.back().h))
        out.back().h = mount(K(q, len(R.back().h) - 1), y);
    return out;
}
int high(const BT& t, int j, int x, const Fees& s, int base) {
    while (j < len(t) && (t[j].at(0).p > x || grade(t[j], j + base, x) > s))
        ++j;
    return j;
}
void lowerLast(BT& t, int q, const Fees& s, int base) {
    if (t.empty())
        return;
    int z = base + len(t) - 1;
    auto& c = t.back();
    auto& e = c.back();
    if (!e.h.empty())
        lowerLast(e.h, q, s, z + 1);
    else if (e.p == q + 1 && grade(c, z) <= s)
        e.p = q;
}
bool removeFirst(BT& t, int q) {
    for (int i = 0; i < len(t); ++i) {
        auto& c = t[i];
        for (int j = 0; j < len(c); ++j) {
            auto& e = c[j];
            bool hit = e.p == q;
            if (hit)
                e.h.clear();
            else {
                if (e.p > q)
                    --e.p;
                hit = removeFirst(e.h, q);
            }
            if (hit) {
                c.resize(j + 1);
                t.resize(i + 1);
                return true;
            }
        }
    }
    return false;
}
// Delete or supply only the forced minimum replies on the actual terminal
// path. There can also be identical-looking columns elsewhere in a word.
void finish(BT& t, Paths paths, bool close) {
    Frame frame;
    if (t.empty())
        return;
    int base = len(paths);
    for (auto& c : t)
        addPath(paths, c);
    int z = base + len(t) - 1;
    if (!close) {
        while (len(t) >= 2 && paths[z - 1]) {
            auto m = line(t[len(t) - 2], z - 1).mark;
            if (!m || m->tail.empty() || t.back() != target(m->fee, m->tail, z - 1, z, true))
                break;
            t.pop_back();
            paths.pop_back();
            --z;
        }
    }
    BT& h = t.back().back().h;
    if (!h.empty() && h.front() != bare(z)) {
        finish(h, paths, close);
        paths.pop_back();
        addPath(paths, t.back());
    }
    if (close)
        while (paths[z]) {
            auto m = line(t.back(), z).mark;
            if (!m || m->tail.empty())
                break;
            t.push_back(target(m->fee, m->tail, z, z + 1, true));
            ++z;
            addPath(paths, t.back());
            work.spend(len(t.back()));
            if (len(t) > MaxAtoms)
                too_big();
        }
}
struct Cut {
    int x;
    const Fees& s;
    Price low;
    Fees bottom;
    explicit Cut(int x, const Fees& s) : x(x), s(s) {
        if (pure(s.back())) {
            low = K(x, len(s.back()) - 1);
            bottom = take(s, len(s) - 1);
            pay(bottom, low);
        }
    }
    bool clip(BT& f, int base, Paths relevant) {
        Frame frame;
        for (int i = 0; i < len(f); ++i) {
            int z = base + i;
            auto& c = f[i];
            if (base == x + 1 && c.at(0).p == x) {
                Fees w;
                for (auto& e : c) {
                    pay(w, key(e.h, z));
                    if (w == s) {
                        f.resize(i);
                        return true;
                    }
                }
            }
            Fees w;
            bool full = false;
            for (int j = 0; j < len(c); ++j) {
                auto& e = c[j];
                bool use = e.p >= x && relevant.at(e.p - x);
                pay(w, key(e.h, z));
                bool stop = false;
                if (use && !low.empty() && bottom <= w && w <= s) {
                    e.h = mount(low, z);
                    stop = true;
                } else {
                    if (!e.h.empty() && e.h.front() != bare(z))
                        stop = clip(e.h, z + 1, relevant + Paths{0});
                    if (low.empty() && use && w == s)
                        stop = true;
                }
                if (stop) {
                    c.resize(j + 1);
                    f.resize(i + 1);
                    return true;
                }
                if (use && w > s)
                    full = true;
            }
            relevant.push_back(full);
        }
        return false;
    }
};
BT cover(BT t, int q, const Fees& s, const Paths& paths) {
    if (Cut(q, s).clip(t, q + 1, {1}))
        finish(t, paths, true);
    return t;
}
BT introduce(BT t, int q, const Fees& s, const Col& R, int w, const Paths& p, bool protect) {
    int u = q + 1;
    if (protect)
        finish(t, p, false);
    auto lead = target(s, R, q, u, !protect && t.empty());
    t = remap(std::move(t), q, 1);
    lowerLast(t, q, s, q + 2);
    if (protect) {
        auto a = p;
        addPath(a, lead);
        finish(t, std::move(a), true);
    }
    return remap(BT{lead} + t, u, w - u);
}
void replace(BT& t, int start, int end, int base, BT body) {
    int after = start + len(body), n = after + len(t) - end;
    if (n > MaxAtoms)
        too_big();
    work.spend(n);
    // The prefix is unchanged. Move all references into the surviving suffix.
    auto tail = remap(sub(t, end), base + end, after - end);
    t.resize(start);
    t.reserve(n);
    for (auto& c : body)
        t.push_back(std::move(c));
    for (auto& c : tail)
        t.push_back(std::move(c));
}
bool suppressed(const BT& t, int base, int j, int q, int w, const BT& candidate) {
    if (j >= len(t) || t[j][0].p != q)
        return false;
    int end = bend(t, j + 1, q + 1);
    return candidate < remap(sub(t, j, end), base + j, w - base - j);
}
void shift(BT& t, int i, int q, const Fees& s, const Col& R, const Paths& a, bool protect, bool back) {
    int base = q - i;
    const bool force = !protect && !R.empty();
    int j = high(t, i + 1, q, s, base);
    int u = base + j;
    auto A = sub(t, i + 1, j);
    if (!back) {
        auto keep = protect ? cover(A, q, s, a) : BT{};
        if (keep == A && !force)
            return;
        int w = q + 1 + len(keep);
        auto newTree = introduce(A, q, s, R, w, a, protect);
        if (!suppressed(t, base, j, q, w, newTree))
            append(keep, newTree);
        replace(t, i + 1, j, base, std::move(keep));
        return;
    }
    need(protect || A.empty(), "Missing top cap");
    if (j == len(t) || t[j] != target(s, R, q, u)) {
        if (force) {
            auto low = target(s, R, q, u, true);
            need(j < len(t) && t[j] >= low, "Missing minimum cap");
            if (t[j] == low && bend(t, j + 1, u) == j + 1)
                replace(t, j, j + 1, base, {});
        }
        return;
    }
    int k = high(t, j + 1, u, s, base);
    auto moved = remap(sub(t, j + 1, k), u, q + 1 - u);
    removeFirst(moved, q);
    if (protect)
        finish(moved, a, true);
    if (moved <= A && !force)
        return;
    if (protect)
        need(cover(moved, q, s, a) == A, "Wrong protection prefix");
    int end = bend(t, k, u);
    int cut = introduce(moved, q, s, R, u, a, protect) == sub(t, j, end) ? end : j;
    replace(t, i + 1, cut, base, std::move(moved));
}
void candidates(std::set<Fees>& keys, const BT& t, int i, int end, int base, int q) {
    Frame frame;
    for (; i < end; ++i) {
        int z = i + base;
        Fees w;
        for (auto& e : t[i]) {
            auto h = key(e.h, z);
            pay(w, h);
            work.spend(len(w));
            if (w > baseFee && early(w, q))
                keys.insert(w);
            int d = degree(h);
            if (d < len(h) && len(h[d]) >= 2) {
                auto v = take(w, len(w) - 1);
                pay(v, Price(d + 1, delta));
                if (early(v, q))
                    keys.insert(std::move(v));
            }
        }
        for (auto& e : t[i])
            if (!e.h.empty())
                candidates(keys, e.h, 0, len(e.h), z + 1, q);
    }
}
std::optional<bool> lowGate(const Col& c, int z, const Col& parent) {
    int q = c[0].p;
    Fees U;
    for (auto& s : c) {
        if (s.p != q)
            break;
        U.push_back(key(s.h, z));
    }
    int n = len(U);
    for (int i = 0; i < n; ++i) {
        if (earlier(U[i], q))
            continue;
        int d = degree(U[i]);
        if (U[i] > K(q, d))
            return {};
        if (i + 1 == n)
            return n < len(c);
        auto& h = U[i + 1];
        if (pure(h) && i + 2 == n)
            return true;
        if (!d || h >= Price(d, delta))
            return {};
        int cut = i + 1 + pure(h);
        return !U.at(cut).empty() || cut + 1 < len(c);
    }
    if (degree(U.back()) == len(U.back()))
        return {};
    auto r = line(parent, q);
    if (r.mark && r.mark->fee == U)
        return n < len(c);
    if (U > r.grade)
        return false;
    if (port(parent, q, U))
        return n < len(c);
    return {};
}
void wrap(BT& t, int i, int q, bool force, bool back) {
    int base = q - i;
    Col lead = bare(q) + remap(t[i], q, 1);
    if (!back) {
        int j = high(t, i + 1, q, single, base);
        if (j == i + 1 && !force)
            return;
        auto v = BT{lead} + remap(sub(t, i + 1, j), q, 1);
        if (suppressed(t, base, j, q, q + 1, v))
            v.clear();
        replace(t, i + 1, j, base, std::move(v));
    } else {
        if (i + 1 == len(t) || t[i + 1] != lead) {
            need(!force, "Missing low cap");
            return;
        }
        int j = high(t, i + 2, q + 1, single, base);
        if (j == i + 2 && !force)
            return;
        auto p = remap(sub(t, i + 2, j), q + 1, -1);
        int cut = bend(t, j, q + 1) == j ? j : i + 1;
        replace(t, i + 1, cut, base, std::move(p));
    }
}
void apply(BT& t, int i, const Paths& paths, Phase phase, bool back) {
    if (!paths.back())
        return;
    int q = len(paths) - 1;
    if (phase == Phase::low) {
        if (t[i].empty() || t[i].front().h.empty())
            return;
        int p = t[i].front().p;
        auto flag = lowGate(t[i], q, p ? t.at(p - q + i) : Col{});
        if (flag)
            wrap(t, i, q, *flag, back);
    } else if (phase == Phase::top) {
        auto r = line(t[i], q);
        if (r.mark)
            shift(t, i, q, r.mark->fee, r.mark->tail, paths, false, back);
        else if (auto s = pureTop(t, i, q, r); !s.empty())
            shift(t, i, q, s, {}, paths, false, back);
    } else if (i + 1 < len(t) && t[i + 1].front().p == q) {
        std::set<Fees> keys;
        candidates(keys, t, i + 1, bend(t, i + 1, q), q - i, q);
        auto act = [&](const Fees& s) {
            auto R = port(t[i], q, s);
            if (!R || (R->empty() && pureTop(t, i, q, line(t[i], q)) == s))
                return;
            shift(t, i, q, s, *R, paths, true, back);
        };
        if (back)
            for (auto& s : keys)
                act(s);
        else
            for (auto it = keys.rbegin(); it != keys.rend(); ++it)
                act(*it);
    }
}
BT transform(BT t, Paths paths, Phase phase, bool back) {
    Frame frame;
    int base = len(paths);
    bool first = phase == Phase::top ? !back : back;
    bool defer = phase == Phase::low && back;
    BT staged;
    for (int i = 0; i < len(t); ++i) {
        if (!i && !base)
            paths.push_back(1);
        else
            addPath(paths, t[i]);
        if (first)
            apply(t, i, paths, phase, back);
        // In the reverse low pass later gates compare against the incoming
        // parent, not against a parent with partly restored attachments.
        if (defer)
            staged.push_back(t[i]);
        auto& row = defer ? staged.back() : t[i];
        for (auto& slot : row)
            if (!slot.h.empty())
                slot.h = transform(std::move(slot.h), paths, phase, back);
    }
    if (!first)
        for (int i = len(t) - 1; i >= 0; --i) {
            paths.resize(base + i + 1);
            apply(t, i, paths, phase, back);
        }
    return defer ? std::move(staged) : std::move(t);
}
} // namespace
BT inflate(const BT& t) {
    auto a = transform(t, {}, Phase::top, false);
    a = transform(std::move(a), {}, Phase::protect, false);
    return transform(std::move(a), {}, Phase::low, false);
}
BT deflate(const BT& t) {
    auto a = transform(t, {}, Phase::low, true);
    a = transform(std::move(a), {}, Phase::protect, true);
    return transform(std::move(a), {}, Phase::top, true);
}
} // namespace btbms::detail
