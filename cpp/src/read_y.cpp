// Read the real payments of each active Y address (PROOF §7), with
// subsumed high rows removed only after resolving the issuer and transfers.
#include "packets.hpp"
namespace btbms::detail {

YPacket bill(const FeesY& seq) {
    V<YTree> kids;
    int i = 0;
    for (; i < len(seq) && !seq[i].kids.empty(); ++i) {
        auto& t = seq[i].kids.front();
        auto w = seq[i];
        if (t.low.empty())
            w.kids.erase(w.kids.begin());
        kids.emplace_back(t.tip, std::move(w));
    }
    V<Expr<Y>> light;
    for (; i < len(seq); ++i)
        light.push_back(cnf(seq[i].value));
    Y tail = expand(Expr<Y>::number(std::move(light)));
    if (kids.empty() && std::all_of(tail.begin(), tail.end(), [](const N& n) { return n == 1; }))
        tail.insert(tail.begin(), N(1));
    return {std::move(kids), std::move(tail)};
}
FeesY contract(const YPacket& v) {
    need(!v.empty(), "Empty private price");
    FeesY result;
    for (auto& t : v.kids) {
        auto w = t.low;
        if (w.kids.empty() || *w.kids.front().tip != *t.tip || w.kids.front().low.empty())
            w.kids.insert(w.kids.begin(), YTree(t.tip));
        result.push_back(std::move(w));
    }
    auto tail = v.value;
    if (v.kids.empty() && std::all_of(tail.begin(), tail.end(), [](const N& n) { return n == 1; })) {
        need(!tail.empty());
        tail.erase(tail.begin());
    }
    for (auto& x : cnf(tail).parts())
        result.push_back({{}, expand(x)});
    return result;
}

namespace {
enum class Kind { none, issuer, complete, high };
struct EventRef {
    Kind kind = Kind::none;
    int col = -1, from = -1, d = 0;
};
struct Link {
    int col = -1;
    bool full = false;
    int t = 0, f = 0;
};
struct Position {
    std::map<A, EventRef> cover;
    std::map<A, int> issued;
    int owner = -1, mark = -1, end = 0, stop = 0, D = 0, effective = 0, lowIndex = -1, transfer = -1;
    A orig, low;
    Ids parents;
    V<std::pair<int, int>> segments;
    bool plus = false, omit = false, visiting = false;
    Link link;
    V<std::pair<int, EventRef>> levels;
    std::map<Ids, YPacket> cache;
};
struct Reader {
    Y y;
    Table a;
    V<Events> rows;
    V<Position> pos;
    explicit Reader(const Y& head) : y(baseY + head), pos(y.size()) {
        ContextY ctx(y, false, true);
        rows = ctx.events();
        a = std::move(ctx.a);
        for (int i = 3; i < len(y); ++i) {
            pos[i].stop = i + 1;
            if (a[i][2] >= P)
                issue(i);
        }
        for (int i = 3; i < len(y); ++i)
            if (pos[i].owner >= 0)
                zones(i);
        for (int i = 3; i < len(y); ++i)
            if (pos[i].mark >= 0)
                links(i);
        for (int i = 3; i < len(y); ++i)
            if (a[i][2] >= P)
                entries(i);
    }
    void issue(int i) {
        auto& s = pos[i];
        auto& r = rows[i];
        for (int k = 0; k < len(r); ++k) {
            auto& [h, m] = r[k];
            if (!h.d()) {
                s.parents.push_back(m);
                continue;
            }
            auto l = low_event(h, m);
            if (k + 1 == len(r)) {
                s.mark = m;
                s.orig = h;
                s.low = l;
            }
            if (r[0].second != m)
                continue;
            s.issued[l] = k;
            if (k + 1 == len(r)) {
                s.owner = m;
                s.D = h.d();
                for (int j = 0; j < len(r); ++j)
                    if (r[j].first == l) {
                        s.lowIndex = j;
                        break;
                    }
                need(s.lowIndex >= 0);
            }
        }
        if (s.issued.empty())
            return;
        s.end = ystop(y, i + 1, y[i]);
        for (auto& [l, k] : s.issued) {
            auto& [h, m] = r[k];
            EventRef flag{k + 1 == len(r) ? Kind::issuer : Kind::complete, i, m, h.d()};
            work.spend(s.end - i);
            for (int j = i; j < s.end; ++j)
                pos[j].cover[l] = flag;
        }
    }
    void zones(int i) {
        auto& s = pos[i];
        int m = s.owner, j = i + 1;
        auto& l = s.low;
        s.effective = s.D;
        auto secondary = [&](int u) {
            auto& t = pos[u];
            return t.mark == m && a[u][i] == L && t.low == l && t.parents.back() == m;
        };
        while (j < s.end && secondary(j) && pos[j].orig.d() == 1) {
            int k = ystop(y, j + 1, y[j]);
            s.segments.emplace_back(j, k);
            j = k;
        }
        s.stop = j;
        int p = i + 1;
        if (p >= s.end)
            return;
        if (a[p][i] == L) {
            auto& r = rows[p];
            int ix = find_ix(r, std::pair{l, m});
            if (ix < len(r)) {
                int k = ix + 1;
                while (k < len(r) && r[k].second == m)
                    ++k;
                if (ix + 1 < k && k < len(r) && r[k - 1].first.d() && k - ix - 1 < s.D) {
                    s.plus = true;
                    s.stop = p;
                    s.effective = r[k - 1].first.d();
                    s.transfer = k - 1;
                    return;
                }
            }
        }
        if (a[p][i] >= B || (pos[p].mark == m && pos[p].parents.back() != m)) {
            s.plus = true;
            s.stop = p;
        } else if (secondary(p) && pos[p].orig.d() > 1) {
            s.plus = true;
            s.stop = p;
            s.effective = pos[p].orig.d();
            if (p + 1 == len(y) || y[p + 1] <= y[p])
                ++s.stop;
        } else if (!s.segments.empty()) {
            auto [u, v] = s.segments.front();
            if (v > u + 1 && a[u + 1][m] >= B) {
                bool single = v == u + 2 && a[u + 1][2] == B && a[u + 1][m] == B && a[u + 1][u] < B;
                if (!single) {
                    s.plus = true;
                    s.stop = p;
                    s.effective = 1;
                } else if (s.segments.size() > 1) {
                    s.plus = true;
                    s.stop = v + (s.segments[1].second == v + 1);
                    s.effective = 1;
                }
            }
        }
    }
    void links(int i) {
        auto& s = pos[i];
        int m = s.mark, j = s.stop;
        if (j >= len(y))
            return;
        auto& r = rows[j];
        auto& next = pos[j];
        A l = low_event(s.orig, i);
        int t = 0, f = 0;
        while (t < len(r) && r[t].first < s.orig)
            ++t;
        while (f < len(r) && r[f].first != l)
            ++f;
        auto same = [&](int end) {
            return std::all_of(r.begin(), r.begin() + end, [&](auto& x) { return x.second == i; });
        };
        if (f < len(r) && same(f + 1)) {
            if (t < len(r)) {
                if (!same(t))
                    return;
            } else if (next.issued.contains(l))
                t = next.issued.at(l);
            else
                return;
            s.link = {j, true, t, f};
            if (t + 1 == len(r) && next.owner == i && !next.plus && next.stop == next.end)
                next.omit = true;
        } else if (s.owner >= 0 && !s.plus) {
            int k = s.lowIndex + 1;
            if (len(r) > k && r[k].second < m && r[0].second == i && r[k - 1].first == s.low &&
                std::all_of(r.begin() + 1, r.begin() + k, [&](auto& x) { return x.second == m; }))
                s.link = {j, false, k, 0};
        }
    }
    void entries(int i) {
        auto& s = pos[i];
        auto& r = rows[i];
        for (int k = 0; k < len(r); ++k) {
            auto& [h, t] = r[k];
            if (h.d()) {
                if (k + 1 < len(r) &&
                    !(s.owner >= 0 && k > s.lowIndex && (!s.plus || h.d() >= s.effective)))
                    s.levels.push_back({t, {Kind::high, -1, -1, h.d()}});
                continue;
            }
            EventRef fee;
            if (auto it = s.cover.find(h); it != s.cover.end()) {
                auto& obj = it->second;
                int j = obj.col;
                if (i == j || k + 1 < len(r) || i + 1 < pos[j].end)
                    fee = obj;
                else if (i + 1 < len(y) && pos[i + 1].issued.contains(h)) {
                    fee = pos[i + 1].cover.at(h);
                    auto& z = pos.at(fee.col);
                    if (fee.kind == Kind::issuer && !z.plus && z.end == z.stop)
                        z.omit = true;
                }
            }
            s.levels.emplace_back(t, fee);
        }
    }
    YPacket price(EventRef f, const Ids& path) {
        Frame frame;
        if (f.kind == Kind::none)
            return {};
        if (f.kind == Kind::high)
            return up<Y>(f.d);
        if (f.kind == Kind::complete)
            return up(f.d - 1, highest(index(path, f.from) + 1));
        auto& s = pos.at(f.col);
        auto cut = take(path, index(path, s.owner) + 1);
        if (s.plus)
            return up(s.D - 1, highest(len(cut)));
        if (auto it = s.cache.find(cut); it != s.cache.end())
            return it->second;
        need(!s.visiting, "Cyclic private fee");
        s.visiting = true;
        FeesY fees;
        for (auto& [u, v] : s.segments)
            fees.push_back(packet(u + 1, v, y[u], cut));
        auto h = bill(fees);
        need(packets(h, highest(len(cut))) <= 0, "Private fee exceeds the owner");
        s.visiting = false;
        return s.cache[cut] = up(s.D - 1, std::move(h));
    }
    ChargesY receive(int i, int start, const Ids& path) {
        auto& z = pos[i];
        ChargesY out;
        for (int j = start; j < len(z.levels); ++j) {
            auto& [q, f] = z.levels[j];
            out.emplace_back(q, price(f, path));
        }
        if (z.mark >= 0)
            append(out, amount(i, path));
        return out;
    }
    ChargesY amount(int i, const Ids& path) {
        Frame frame;
        auto& s = pos[i];
        int m = s.mark;
        ChargesY out;
        if (auto it = s.cover.find(s.low); it != s.cover.end()) {
            auto f = it->second;
            if (f.kind == Kind::complete || pos[f.col].plus || pos[f.col].D > s.orig.d())
                out.emplace_back(m, YPacket{});
        }
        if (s.transfer >= 0)
            return receive(i + 1, s.transfer, path);
        if (s.owner >= 0 && s.plus && s.effective < s.D && s.stop == i + 1 && i + 1 < len(y)) {
            auto& v = pos[i + 1];
            if (v.mark == m && v.low == s.low && a[i + 1][i] == L)
                return amount(i + 1, path);
        }
        auto [z, full, t, f] = s.link;
        if (z < 0)
            return out;
        auto& r = rows[z];
        bool own = r[t].second == i, post = t + 1 < len(r);
        if (own) {
            auto h = post ? up(r[t].first.d() - 1, highest(len(path) + 1))
                          : price({Kind::issuer, z}, path + Ids{i});
            out = {{m, std::move(h)}};
        } else if (full && f + 1 < t)
            out = {{m, up<Y>(r[t - 1].first.d())}};
        auto p = full ? path + Ids{i} : take(path, index(path, r.at(1).second) + 1);
        if (post) {
            if (!own)
                append(out, receive(z, t, p));
        } else
            append(out, amount(z, p));
        if (full) {
            auto key = highest(len(path) + 1);
            for (int k = 0; k < len(out); ++k) {
                auto [d, v] = split(out[k].second);
                if (packets(v, key) >= 0) {
                    out.resize(k + 1);
                    out.back().second = up<Y>(d + 1);
                    break;
                }
            }
        }
        return out;
    }
    YPacket packet(int i, int end, const N& parent, const Ids& path) {
        Frame frame;
        YPacket out;
        while (i < end) {
            if (pos[i].omit) {
                need(pos[i].stop > i);
                i = pos[i].stop;
                continue;
            }
            if (y[i] == parent + 1) {
                Y z{1};
                for (int j = i; j < end; ++j)
                    z.push_back(y[j] - parent + 1);
                out.value = expand(thinLog(z));
                break;
            }
            int j = ystop(y, i + 1, y[i]);
            out.kids.push_back(child(i, j, path));
            i = j;
        }
        return out;
    }
    YTree child(int i, int end, const Ids& path) {
        auto& c = a[i];
        int j = len(path) - 1;
        while (j >= 0 && c.at(path[j]) < B)
            --j;
        need(j >= 0, "No second-row parent");
        auto t = take(path, j + 1);
        if (c[2] >= P) {
            ChargesY r;
            for (auto& [q, h] : receive(i, 2, t)) {
                int k = index(t, q);
                while (!r.empty() && r.back().first == k && packets(r.back().second, h) < 0)
                    r.pop_back();
                r.emplace_back(k, h);
            }
            return charged<Y>(sat(j), std::move(r), packet(pos[i].stop, end, y[i], t + Ids{i}));
        }
        need(c[2] == B, "Unexpected lower child");
        int q = t.back(), k = i + 1;
        Table raw{{}, {L}, {L, B}};
        Ids names(y.size(), -1);
        names[0] = 0;
        names[1] = 1;
        names[i] = 2;
        Ids real{i};
        YTip tip;
        tip.k = 2 * j;
        V<std::pair<int, int>> cuts;
        while (k < end) {
            auto& v = a[k];
            int u = len(real) - 1;
            while (u >= 0 && v[real[u]].empty())
                --u;
            need(u >= 0);
            int p = real[u];
            if (p == i && v[i] == L)
                break;
            if (v[q] == B) {
                Row f{L, B};
                for (int b : real)
                    f.push_back(reindex(v[b], names));
                names[k] = len(raw);
                raw.push_back(std::move(f));
                real.push_back(k++);
            } else {
                need(v[q] == L);
                int e = std::min(end, ystop(y, k, y[p]));
                need(e > k);
                cuts.emplace_back(len(raw), names[p]);
                tip.weak.push_back(packet(k, e, y[p], take(t, j)));
                k = e;
            }
        }
        tip.body = decode(raw);
        for (auto it = cuts.rbegin(); it != cuts.rend(); ++it) {
            auto [b, p] = *it;
            N marker = -tip.body.at(p);
            tip.body.insert(tip.body.begin() + b, marker);
        }
        return YTree(std::move(tip), packet(k, end, y[i], t));
    }
};
} // namespace
V<YTree> readY(const Y& h) {
    Reader r(h);
    auto p = r.packet(3, len(r.y), 4, {2});
    need(p.value.empty() &&
             std::all_of(p.kids.begin(), p.kids.end(), [](auto& x) { return x.tip->k == 1; }),
         "Invalid Y root");
    return p.kids;
}
} // namespace btbms::detail
