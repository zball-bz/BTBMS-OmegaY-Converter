// Mass on long uniform grade intervals. See full/polynomial_y.md and
// full/chain_mass.md. Breakpoints are recorded addresses, never JS numbers.
#include "chain.hpp"

namespace btbms::detail {
namespace {
using Matrix = V<Y>;
using Point = std::pair<A, N>;

Matrix unit(int n) {
    Matrix a(n);
    for (int i = 0; i < n; ++i) {
        a[i].resize(i + 1);
        a[i][i] = 1;
    }
    return a;
}
Matrix advanceWeight(const Matrix& a) {
    int n = len(a);
    work.spend(1LL * n * n * n / 6 + 1);
    Matrix b = unit(n);
    for (int j = 1; j < n; ++j) {
        std::fill(b[j].begin(), b[j].end(), 0);
        for (int k = 1; k <= j; ++k)
            if (a[j][k] != 0)
                for (int h = 1; h <= k; ++h)
                    b[j][h] += a[j][k] * b[k - 1][h - 1];
        b[j][0] = a[j][0] + b[j][1];
    }
    return b;
}
// P_(d-1) is integer valued of degree at most n(n-1)/2. Interpolate
// from consecutive points, avoiding d iterations when d is very large.
Matrix weights(int n, const N& d) {
    int m = n * (n - 1) / 2;
    auto a = unit(n);
    if (d <= m) {
        int count = small(d);
        for (int i = 0; i < count; ++i)
            a = advanceWeight(a);
        return a;
    }
    N z = 1;
    for (int i = 1; i <= m; ++i)
        z = z * (d - i) / i;
    if (m % 2)
        z = -z;
    Matrix out = unit(n);
    for (int i = 0; i < n; ++i)
        out[i][i] = z;
    for (int j = 1; j <= m; ++j) {
        z = -z * (d - j + 1) * (m - j + 1) / (N(j) * (d - j));
        a = advanceWeight(a);
        for (int i = 0; i < n; ++i)
            for (int k = 0; k <= i; ++k)
                out[i][k] += z * a[i][k];
    }
    return out;
}
Matrix forward(int k, const N& d) {
    if (k == 1)
        return {{1}, {d, 1}};
    if (k > 56)
        too_big();
    Matrix w = weights(k + 1, d), out = unit(k + 1);
    for (int j = 1; j <= k; ++j)
        for (int i = 0; i < j; ++i)
            if (w[j][i] != 0)
                for (int r = 0; r <= i; ++r)
                    out[j][r] -= w[j][i] * out[i][r];
    for (int i = 0; i < k; ++i)
        out[k][i] = out[k - 1][i] - out[k][i] - int(i == k - 1);
    return out;
}
N dot(const Y& a, const Y& x) {
    N s = 0;
    for (int i = 0; i < len(a); ++i)
        if (a[i])
            s += a[i] * x[i];
    return s;
}
void solve(const Matrix& a, Y& x) {
    for (int i = 1; i < len(x); ++i)
        for (int j = 0; j < i; ++j)
            if (a[i][j] != 0)
                x[i] -= a[i][j] * x[j];
}
struct Cache {
    std::map<std::pair<int, N>, Matrix> known;
    const Matrix& get(int k, const N& d) {
        auto it = known.find({k, d});
        if (it == known.end()) {
            if (known.size() > 768)
                known.clear();
            it = known.emplace(std::pair{k, d}, forward(k, d)).first;
        }
        return it->second;
    }
};
bool past(const A& candidate, const A& limit) {
    if (limit.empty())
        return false;
    for (int i = 0; i < std::min(len(candidate.path), len(limit.path)); ++i)
        if (candidate.path[i] != limit.path[i])
            return candidate.path[i] > limit.path[i];
    return false;
}
// The graph at a row h has j -> q exactly if column j reaches h at q.
// Only these edges can transport mass during this event.
struct Band {
    const Table& a;
    const Y& values;
    Cache& matrices;
    int n;
    N maximum = -1;
    std::map<std::pair<A, int>, std::set<N>> cuts;
    std::map<A, N> masses;
    std::map<A, A> floors;
    std::map<N, Point> charges;
    std::optional<Point> full;
    Band(const Table& t, const Y& v, Cache& cache, int i) : a(t), values(v), matrices(cache), n(i) {
        if (n > MaxLength)
            too_big();
        work.spend(1LL * n * n);
        for (int j = 1; j <= n; ++j)
            for (auto& h : a[j])
                if (!h.empty()) {
                    maximum = std::max(maximum, h.path[0].second);
                    A prefix;
                    for (auto& [q, d] : h.path) {
                        cuts[{prefix, q}].insert(d);
                        prefix.path.emplace_back(q, d);
                    }
                }
    }

    struct Query {
        Band& b;
        const N target;
        const A limit;
        Y v;
        A last;
        int n;
        Query(Band& b, const N& t, const A& h)
            : b(b), target(t), limit(h), v(take(b.values, b.n + 1)), n(b.n) {
            v.emplace_back(0);
        }
        V<unsigned char> active(const A& h, int r) {
            work.spend(1LL * (n - r + 1) * (n - r + 1));
            V<unsigned char> used(n + 1);
            used[r] = 1;
            for (int j = r + 1; j <= n; ++j)
                for (int p = r; p < j; ++p)
                    if (used[p] && b.a[j][p] >= h) {
                        used[j] = 1;
                        break;
                    }
            return used;
        }
        bool uniform(const A& pre, int r, const N& left, const N& right) {
            A first = extend(pre, r, left);
            if (r < n && b.a[n][r] < first)
                return false;
            auto used = active(first, r);
            Ids path;
            for (int p = r; p < n; ++p)
                if (used[p] && b.a[n][p] >= first)
                    path.push_back(p);
            path.push_back(n);
            int k = len(path);
            path.push_back(n + 1);
            Y source;
            for (int p : path)
                source.push_back(v[p]);
            if (left > 0)
                solve(b.matrices.get(k, left), source);
            auto transfer = [&](const N& d) {
                auto& m = b.matrices.get(k, d);
                for (int j = 0; j <= k; ++j)
                    v[path[j]] = dot(m[j], source);
                last = extend(pre, r, d - 1);
            };
            auto mass = [&](const N& d) { return dot(b.matrices.get(k, d).back(), source); };
            if (target && mass(right) >= target) {
                N lo = left, hi = right;
                while (lo + 1 < hi) {
                    work.spend(1LL * k * k + 1);
                    N mid = (lo + hi) / 2;
                    if (mass(mid) >= target)
                        hi = mid;
                    else
                        lo = mid;
                }
                if (lo > left)
                    transfer(lo);
                return walk(extend(pre, r, lo), r, lo);
            }
            transfer(right);
            return false;
        }
        bool series(const A& pre, int r, const N& count) {
            if (!count || past(extend(pre, r, 0), limit))
                return count != 0;
            std::set<N> breaks;
            if (auto it = b.cuts.find({pre, r}); it != b.cuts.end())
                breaks = it->second;
            int k = len(pre.path);
            if (len(limit.path) > k && starts(limit.path, pre.path) && limit.path[k].first == r)
                breaks.insert(limit.path[k].second);
            N p = 0;
            for (auto& d : breaks) {
                if (d >= count)
                    break;
                if (p < d && uniform(pre, r, p, d))
                    return true;
                if (walk(extend(pre, r, d), r, d))
                    return true;
                p = d + 1;
            }
            if (p == count)
                return false;
            if (past(extend(pre, r, p), limit))
                return true;
            return uniform(pre, r, p, count);
        }
        bool walk(const A& h, int r, const N& d) {
            Frame frame;
            if (past(h, limit))
                return true;
            auto used = active(h, r);
            if (d)
                for (int j = r + 1; j <= n; ++j)
                    if (used[j] && series(h, j, d))
                        return true;
            if (!limit.empty() && h > limit)
                return true;
            for (int j = r + 1; j <= n; ++j)
                if (used[j])
                    for (int p = r; p < j; ++p)
                        if (used[p] && b.a[j][p] >= h)
                            v[j] -= v[p];
            if (used[n]) {
                v.back() += v[n];
                last = h;
                if (target && v.back() >= target)
                    return true;
            }
            return h == limit;
        }
        Point compute() {
            for (int r = 0; r < n; ++r)
                if (series(A{}, r, b.maximum + 1))
                    return {last, v.back()};
            need(v[n] == 1, "Incorrect final band mass");
            b.full = Point{last, v.back()};
            if (target > v.back())
                return {A(n, target - v.back() - 1), target};
            return *b.full;
        }
    };
    Point all() {
        if (!full)
            Query(*this, 0, {}).compute();
        need(full.has_value());
        return *full;
    }
    Point takeMass(const N& amount) {
        if (charges.contains(amount))
            return charges.at(amount);
        auto p = Query(*this, amount, {}).compute();
        masses[p.first] = p.second;
        return charges[amount] = p;
    }
    N mass(const A& h) {
        if (h.empty())
            return 0;
        if (masses.contains(h))
            return masses.at(h);
        if (h.path[0].first == n)
            return all().second + h.degree() + 1;
        auto [x, m] = Query(*this, 0, h).compute();
        need(x == h, "Invalid band address");
        return masses[h] = m;
    }
    A floor(const A& h) {
        if (h.empty() || h.path[0].first > n)
            return h;
        if (h.path[0].first == n) {
            N d = h.path[0].second - (h.path.size() > 1);
            return d < 0 ? all().first : A(n, d);
        }
        if (floors.contains(h))
            return floors.at(h);
        auto [x, m] = Query(*this, 0, h).compute();
        masses[x] = m;
        return floors[h] = x;
    }
};

struct LargeTable {
    Table a;
    Y values;
    Cache cache;
    V<std::unique_ptr<Band>> p;
    Band& profile(int j) {
        if (!p.at(j))
            p[j] = std::make_unique<Band>(a, values, cache, j);
        return *p[j];
    }
    void appendRow(Row c, const N& x) {
        values.push_back(x);
        a.push_back(std::move(c));
        p.emplace_back();
    }
    Row read(N number) {
        Row c(a.size());
        for (int j = len(c) - 1; j >= 0; --j)
            if (number > values[j]) {
                auto [h, m] = profile(j).takeMass(number - values[j]);
                c[j] = std::move(h);
                number -= m;
            }
        valid(number == 1, "Y_INVALID");
        return c;
    }
    Row copy(const Row& old, int x, int shift) {
        Row c = take(old, x);
        A b = moved(old.at(x), x, shift);
        for (int j = x; j < x + shift; ++j)
            c.push_back(std::min(a.at(x + shift)[j], profile(j).floor(b)));
        for (int j = x; j < len(old); ++j)
            c.push_back(moved(old[j], x, shift));
        return c;
    }
    Records input(const Y& y) {
        int x = 0, width = 1;
        for (int j = 0; j < len(y); ++j) {
            auto c = read(y[j]);
            if (j) {
                bool renew = j == 1;
                if (!renew) {
                    int src = x + 1 + (j - x - 1) % width;
                    auto upper = copy(a.at(src), x, j - src);
                    valid(
                        !std::lexicographical_compare(upper.rbegin(), upper.rend(), c.rbegin(), c.rend()),
                        "Y_BOUND@" + std::to_string(j + 1));
                    renew = upper != c;
                }
                if (renew && j + 1 < len(y)) {
                    x = bad_root(read(y[j] + 1));
                    valid(x >= 0, "Y_INVALID");
                    width = j - x;
                }
            }
            appendRow(std::move(c), y[j]);
        }
        return record(a);
    }
    Y output(const Records& r) {
        for (auto& row : r) {
            Row c(a.size());
            for (auto& [q, h] : row) {
                c.at(q) = h;
                for (int j = 0; j < q; ++j)
                    if (a[q][j] > c[j])
                        c[j] = std::max(c[j], std::min(a[q][j], profile(j).floor(h)));
            }
            N value = 1;
            for (int i = 0; i < len(c); ++i)
                if (!c[i].empty())
                    value += profile(i).mass(c[i]);
            appendRow(std::move(c), value);
        }
        return values;
    }
};
} // namespace
V<Y> rowWeights(int size, const N& d) {
    if (size > 56 || d < 0)
        too_big();
    return weights(size, d + 1);
}

Records read_records(const Y& y) {
    if (len(y) > 1 && y[1] > 14)
        return LargeTable{}.input(y);
    return record(ContextY(y, true).a);
}
Y write_records(const Records& r) {
    if (*levels(r).rbegin() > 12)
        return LargeTable{}.output(r);
    return decode(fill(r));
}
} // namespace btbms::detail
