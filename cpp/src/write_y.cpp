// Inverse payment reader. Emit only strict records until the delayed
// private subtrees have been inserted, then recover numeric masses once.
// See experimental/graded_record_write.md and PROOF §§8–9.
#include "packets.hpp"

namespace btbms::detail {
namespace {
const FeesY unit{YPacket{}};
int compare(const FeesY& a, const FeesY& b) {
    return lex(a, b, packets<Y>);
}
FeesY add(FeesY a, const FeesY& b) {
    need(!b.empty(), "Empty payment");
    while (!a.empty() && packets(a.back(), b.front()) < 0)
        a.pop_back();
    append(a, b);
    return a;
}
FeesY difference(const FeesY& a, const FeesY& b) {
    int i = 0;
    while (i < len(a) && i < len(b) && a[i] == b[i])
        ++i;
    return sub(b, i);
}
struct Holder {
    A h;
    FeesY before;
    YPacket top;
};
struct Axis {
    Row axes{L, B};
    V<FeesY> fees{unit, unit};
    V<Holder> holders;
};
struct Nominal {
    A low;
    int D = 0, e = 0, q = -1;
};
struct Allocation {
    Axis axis;
    ChargesY rest;
    Nominal mark, bridge;
};
struct Signal {
    int q;
    FeesY cost;
    Ids path;
};
struct Issue {
    int q;
    FeesY cost;
    int end;
};
struct Future {
    int parent;
    A row;
    bool more;
    int q = -1;
    FeesY price;
    bool body = false;
};
using Record = V<std::pair<int, A>>;
Record records(const Row& c) {
    Record r;
    for (int i = len(c) - 1; i >= 0; --i)
        if (!c[i].empty() && (r.empty() || c[i] > r.back().second))
            r.emplace_back(i, c[i]);
    return r;
}
struct Writer {
    Table a{{}, {L}, {L, B}};
    std::map<int, Axis> axis{{2, Axis{}}};
    std::map<int, Issue> shared, primary;
    std::map<int, Signal> signals;
    int size() const { return len(a); }
    void push(Row c) {
        need(len(c) == size(), "Wrong width while emitting a column");
        if (size() >= MaxLength)
            too_big();
        work.spend(len(c) + 1);
        a.push_back(std::move(c));
    }
    Row start(int u) const {
        Row c(size());
        for (int i = 0; i < u; ++i)
            if (!a.at(u)[i].empty())
                c[i] = L;
        c.at(u) = L;
        return c;
    }
    void grant(Row& c, int q, const A& h) const {
        c.at(q) = h;
        for (int j = 0; j < q; ++j)
            c[j] = a.at(q)[j].empty() ? A{} : L;
    }
    void extra(int z, int i, const A& h, int j) {
        auto c = a.at(z);
        c.push_back(L);
        c.resize(size());
        grant(c, i, high_event(low_event(h, i), j));
        push(std::move(c));
    }
    void emit(int i, const A& h, const YPacket& price, const Ids& path) {
        int z = size();
        Row c = a.at(i);
        c.resize(z);
        grant(c, i, h);
        push(std::move(c));
        int j = find_ix(path, i);
        auto route = j == len(path) ? path + Ids{i} : take(path, j + 1);
        auto [d, p] = split(price);
        need(d + 1 == h.d(), "Mismatched shared row");
        for (auto& v : contract(p)) {
            int t = size();
            extra(z, i, h, 1);
            children(t, route, v);
        }
        shared[z] = {i, {price}, size()};
    }
    void privateRows(int z, int q, const FeesY& price, const Ids& early) {
        auto tail = split(price.at(0)).second;
        FeesY values;
        if (!tail.kids.empty() && tail.kids[0].tip->k >= 2 * (len(early) - 1))
            values = {tail};
        else
            values = contract(tail);
        for (auto& p : values) {
            int m = size();
            A h = a.at(z).at(q);
            extra(z, q, h, 1);
            children(m, early, p);
        }
        primary[z] = {q, price, size()};
    }
    void children(int u, const Ids& path, const YPacket& w) {
        for (auto& t : w.kids)
            put(u, path, t);
        if (w.value.empty())
            return;
        int first = size();
        Row prefix = start(u);
        auto t = ContextY(thin(cnf(w.value)));
        for (int j = 1; j < len(t.a); ++j) {
            auto c = prefix;
            for (int k = 1; k < j; ++k)
                c.push_back(moved(t.a[j][k], 1, first - 1));
            push(std::move(c));
        }
    }
    Allocation allocate(int u, const Ids& path, const ChargesY& r, Row& c) {
        Allocation s;
        auto& axes = s.axis.axes;
        auto& fees = s.axis.fees;
        std::map<A, FeesY> lookup{{L, unit}, {B, unit}};
        FeesY total(2);
        auto save = [&](const A& h, const FeesY& pay) {
            need(!pay.empty() && h > axes.back(), "Non-increasing payment row");
            total = add(total, pay);
            axes.push_back(h);
            fees.push_back(pay);
            lookup[h] = pay;
        };
        int i = 0;
        while (i < len(r)) {
            int j = r[i].first;
            int q = path.at(j);
            FeesY charge;
            while (i < len(r) && r[i].first == j)
                charge.push_back(r[i++].second);
            auto target = add(total, charge);
            int before = len(axes);
            auto& parent = axis.at(q);
            for (int k = 0; k <= len(parent.axes); ++k) {
                if (total == target)
                    break;
                bool free = k == len(parent.axes);
                A row = free ? A(q, 0) : parent.axes[k];
                if (!free && row.d() == 0) {
                    if (row <= axes.back())
                        continue;
                    auto& f = parent.fees[k];
                    save(row, compare(target, add(total, f)) < 0 ? difference(total, target) : f);
                    continue;
                }
                int limit = free ? -1 : row.d();
                A low = free ? row : low_event(row, q);
                if (limit >= 0 && high_event(low, limit) <= axes.back())
                    continue;
                int D;
                if (low > axes.back()) {
                    auto rem = difference(total, target);
                    need(!rem.empty());
                    auto [d, v] = split(rem[0]);
                    D = d + !v.empty();
                    if (limit >= 0)
                        D = std::min(limit, D);
                    if (!D) {
                        save(low, unit);
                        continue;
                    }
                    FeesY crossing{up(D - 1, highest(j + 1))};
                    save(low, compare(target, add(total, crossing)) < 0 ? take(rem, 1) : crossing);
                } else if (auto it = lookup.find(low); it != lookup.end()) {
                    D = countDelta(it->second[0]) + 1;
                    if (limit >= 0)
                        D = std::min(limit, D);
                } else if (limit >= 0)
                    D = limit;
                else
                    continue;
                if (total == target)
                    break;
                for (int t = 1; t <= D; ++t) {
                    A h = high_event(low, t);
                    if (h <= axes.back())
                        continue;
                    FeesY full{up<Y>(t)};
                    auto cap = add(total, full);
                    bool post = compare(cap, target) < 0 || (cap == target && i < len(r));
                    auto remainder = difference(total, target);
                    if (post) {
                        s.axis.holders.push_back({h, total, up(t - 1, highest(len(path) + 1))});
                        save(h, full);
                    } else {
                        for (auto& v : remainder)
                            s.rest.emplace_back(j, v);
                        append(s.rest, sub(r, i));
                        auto [d, body] = split(remainder.at(0));
                        auto price = d && body.empty() ? up(d - 1, highest(len(path) + 1)) : remainder[0];
                        s.axis.holders.push_back({h, total, price});
                        s.mark = {low, D, t, q};
                        i = len(r);
                        save(h, remainder);
                    }
                    if (s.rest.empty() && total == target && i < len(r) && q == u && t < D)
                        s.bridge = {low, D, t, q};
                    if (!s.rest.empty() || total == target)
                        break;
                }
                if (!s.rest.empty())
                    break;
            }
            if (len(axes) != before)
                grant(c, q, axes.back());
            need(total == target, "Payment not fully allocated");
        }
        return s;
    }
    bool reuse(int z, int u, int n, const Ids& path, const YTree& item) {
        if (path.back() != u || !axis.contains(u))
            return false;
        FeesY paid;
        for (auto& [j, p] : item.tip->charges)
            if (j == n)
                paid.push_back(p);
        if (paid.empty())
            return false;
        auto [d, tail] = split(paid.back());
        if (tail.empty() || packets(tail, highest(n + 1)) > 0)
            return false;
        for (auto& h : axis.at(u).holders) {
            if (packets(paid.back(), h.top) > 0 || paid != add(h.before, {paid.back()}))
                continue;
            need(item.tip->high.empty());
            emit(u, high_event(low_event(h.h, u), d + 1), paid.back(), path);
            children(z, path, item.low);
            return true;
        }
        return false;
    }
    void saturated(int u, const Ids& path, const YTree& item, Row c) {
        int z = size();
        auto& tip = *item.tip;
        auto s = allocate(u, path, tip.charges, c);
        auto& axes = s.axis.axes;
        auto& fees = s.axis.fees;
        bool primaryRow = false;
        bool bridge = s.bridge.q >= 0;
        auto [low, D, e, q] = bridge ? s.bridge : s.mark;
        bool has = !s.rest.empty();
        A src;
        if (bridge) {
            grant(c, u, high_event(low, D));
            primaryRow = true;
        } else if (has) {
            primaryRow = q == u;
            if (primaryRow && e < D)
                grant(c, u, high_event(low, D));
            src = axes.back();
            axes.pop_back();
            fees.pop_back();
        } else if (fees.back() != unit) {
            low = axes.back();
            int root = low.root();
            if (root == u) {
                auto [d, v] = split(fees.back().at(0));
                need(!v.empty(), "No private row");
                grant(c, u, high_event(low, d + 1));
                primaryRow = true;
            } else
                signals[z] = {root, fees.back(), take(path, index(path, root) + 1)};
        }
        axis[z] = s.axis;
        if (has && !bridge) {
            axis[z].axes.push_back(src);
            axis[z].fees.push_back({s.rest[0].second});
        }
        push(c);
        auto mark = [&](int k) { primary[z] = {u, fees.at(index(axes, low)) + unit, k}; };
        auto& high = tip.high;
        if (bridge || (has && primaryRow && e < D && (!s.rest[0].second.empty() || len(s.rest) > 1))) {
            mark(z + 1);
        } else if (has && !s.rest[0].second.empty()) {
            int j = len(path);
            auto [d, body] = split(s.rest[0].second);
            bool unbounded = body.empty();
            auto top = unbounded ? up(d - 1, highest(j + 1)) : s.rest[0].second;
            FeesY prefix;
            for (auto& v : fees)
                prefix = add(prefix, v);
            ChargesY header;
            for (auto& v : add(prefix, {top}))
                header.emplace_back(j, v);
            bool explicitHigh = false;
            if (!high.empty() && high[0].tip->k == sat(j)) {
                auto& t = *high.front().tip;
                auto& hr = t.charges;
                if (unbounded)
                    explicitHigh = charges(hr, header) > 0 ||
                                   (hr == header && (!t.high.empty() || !high[0].low.empty()));
                else
                    explicitHigh =
                        starts(hr, header) && (hr.size() > header.size() || !high[0].low.empty());
            }
            if (!explicitHigh) {
                need(s.rest.size() == 1, "No carrier");
                emit(z, high_event(low_event(src, z), countDelta(top) + 1), top, path);
            }
            if (primaryRow)
                mark(z + 1);
        } else if (primaryRow) {
            if (has) {
                FeesY hidden;
                if (high.empty()) {
                    auto first = item.low.kids.empty() ? nullptr : &item.low.kids.front();
                    bool same = first && *first->tip == tip;
                    YPacket more = same ? first->low : YPacket{};
                    auto key = highest(len(path));
                    if (!first || tips(*first->tip, tip) <= 0) {
                        if (e > 1) {
                            if (!same || more.empty())
                                hidden.emplace_back();
                        } else if (packets(more, key) <= 0) {
                            hidden.push_back(key);
                            if (more.empty())
                                hidden.emplace_back();
                        }
                    }
                }
                for (auto& v : hidden) {
                    int m = size();
                    extra(z, u, c.at(u), e);
                    children(m, path, v);
                }
                mark(size());
            } else
                privateRows(z, u, fees.back(), path);
        }
        for (auto& t : high)
            put(z, path + Ids{z}, t);
    }
    void put(int u, const Ids& parents, const YTree& item) {
        Frame frame;
        int z = size(), n = item.tip->k / 2;
        auto path = take(parents, n + 1);
        need(n < len(parents), "Insufficient Y ancestors");
        Row c = start(u);
        c.at(1) = B;
        for (int q : path)
            c.at(q) = B;
        if (item.tip->k % 2) {
            if (reuse(z, u, n, path, item))
                return;
            saturated(u, path, item, std::move(c));
        } else {
            push(std::move(c));
            auto& shortWord = item.tip->body;
            Y digits;
            for (auto& x : shortWord)
                if (x >= 0)
                    digits.push_back(x);
            auto cols = ContextY(digits);
            Ids names{0, 1, z};
            std::map<N, int> owner{{4, z}};
            int k = 3, m = 0;
            for (int i = 3; i < len(shortWord); ++i) {
                auto& d = shortWord[i];
                if (d < 0)
                    children(owner.at(-d), take(path, n), item.tip->weak.at(m++));
                else {
                    Row col = a[z];
                    col.resize(size());
                    for (int j = 2; j < k; ++j)
                        col[names.at(j)] = reindex(cols.a.at(k)[j], names);
                    owner[d] = size();
                    names.push_back(size());
                    ++k;
                    push(std::move(col));
                }
            }
            need(m == len(item.tip->weak));
        }
        children(z, path, item.low);
    }
    Future future(int j) const {
        auto f = records(a.at(j));
        need(!f.empty(), "Empty future record");
        Future nxt{f[0].first, f[0].second, len(f) > 1, -1, {}, false};
        auto inspect = [&](const Issue& issue) {
            auto& [q, c, end] = issue;
            nxt.q = q;
            nxt.price = take(c, 1);
            nxt.body = len(c) > 1 || (end < size() && !a[end].at(j).empty());
        };
        if (shared.contains(j))
            inspect(shared.at(j));
        else if (primary.contains(j))
            inspect(primary.at(j));
        return nxt;
    }
    // Deferred inserts use the next REAL column, even across the boundary
    // of a private subtree. Earlier references use the local-to-final index map.
    void render(Records& out, Ids ids = {}, std::optional<Future> after = {}) const {
        Frame frame;
        for (int j = len(ids); j < size(); ++j) {
            Record c = records(a[j]);
            for (auto& [p, h] : c) {
                p = ids.at(p);
                h = reindex(h, ids);
            }
            if (len(out) >= MaxLength)
                too_big();
            ids.push_back(len(out));
            out.push_back(std::move(c));
            if (!signals.contains(j))
                continue;
            auto& [q, cost, path] = signals.at(j);
            auto& low = axis.at(j).axes.back();
            auto [d, v] = split(cost[0]);
            need(len(cost) == 1 && !v.empty() && q == low.root(), "Illegal last fee");
            A H = high_event(low, d + 1);
            std::optional<Future> next = after;
            if (j + 1 < size())
                next = future(j + 1);
            if (next) {
                auto& n = *next;
                if (n.parent > q ||
                    (n.parent == q &&
                     (n.row > H || (n.row == H && (n.more || (n.q == q && n.price == cost && n.body))))))
                    continue;
            }
            Writer b;
            b.a = take(a, j + 1);
            for (auto& [i, state] : axis)
                if (i <= j)
                    b.axis[i] = state;
            if (low.path.size() > 1)
                b.emit(q, H, cost[0], path);
            else {
                Row u = b.start(q);
                u[q] = H;
                b.push(std::move(u));
                b.privateRows(j + 1, q, cost, path);
            }
            b.render(out, ids, next);
        }
    }
};
} // namespace
Y writeY(const V<YTree>& trees) {
    Writer b;
    for (auto& item : trees)
        b.put(2, {2}, item);
    Records r;
    b.render(r);
    return sub(decode(fill(r)), 2);
}
} // namespace btbms::detail
