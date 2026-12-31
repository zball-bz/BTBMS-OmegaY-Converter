// Fundamental-sequence notation M[d][...] and the positive pure-ended
// chains from §16. The closed form avoids quadratic Y ancestor tables.
#include "chain.hpp"
#include <bit>
namespace btbms::detail {
namespace {
constexpr int MaxChainLength = 65536;
constexpr int MaxNesting = 192;
constexpr int ShortcutAt = 129;
using Matrix = V<Y>;

// Replace the final column at a prescribed attachment depth. Only real
// parent indices at or above the pivot move.
BT splice(const BT& f, int pivot, int shift, int depth, const BT& tail) {
    Frame frame;
    need(!f.empty() && depth >= 0, "Invalid branch position");
    auto t = remap(take(f, len(f) - 1), pivot, shift);
    if (!depth) {
        append(t, tail);
        return t;
    }
    Col last = f.back();
    need(!last.empty());
    auto h = std::move(last.back().h);
    last = remap(std::move(last), pivot, shift);
    last.back().h = splice(h, pivot, shift, depth - 1, tail);
    t.push_back(std::move(last));
    return t;
}

// Native arbitrary BT step after the pure endpoint has been passed.
BT branch(const BT& t, int n) {
    if (t.empty() || t.back().empty())
        return take(t, len(t) - 1);
    V<std::pair<int, const BT*>> path{{0, &t}};
    while (!path.back().second->back().back().h.empty()) {
        auto [start, body] = path.back();
        path.emplace_back(start + len(*body), &body->back().back().h);
    }
    auto [start, last] = path.back();
    int depth = len(path) - 1, stop = start + len(*last) - 1;
    int root = last->back().back().p;
    auto query = take(last->back(), len(last->back()) - 1);
    if (depth && query.empty() && root == start - 1) {
        auto& owner = path[depth - 1].second->back();
        auto c = take(owner, len(owner) - 1);
        Slot slot{owner.back().p, take(*last, len(*last) - 1)};
        if (1LL * (n + 1) * (1 + atoms(slot.h)) > MaxAtoms)
            too_big();
        c.insert(c.end(), n + (owner.size() == 1), slot);
        return splice(t, 0, 0, depth - 1, BT{c});
    }
    if (!n)
        return splice(t, 0, 0, depth, {});
    int level = depth;
    while (level > 0 && path[level].first > root)
        --level;
    auto [origin, body] = path[level];
    int pos = root - origin, width = stop - root;
    auto& col = body->at(pos);
    int i = 0, j = 0;
    while (i < len(col) && j < len(query)) {
        int order = cmp(key(col[i].h, root), key(query[j].h, stop));
        i += order <= 0;
        j += order >= 0;
    }
    auto restore = sub(col, i);
    auto suffix = sub(*body, pos + 1);
    if (1LL * (1 + atoms(suffix) + atoms(BT{restore}) + atoms(BT{query})) * n > MaxAtoms ||
        1LL * (depth - level) * n + depth > MaxNesting)
        too_big();
    BT z;
    for (int k = n; k; --k) {
        work.spend(len(z) + 1);
        auto head = remap(query, root, (k - 1) * width);
        int d = k * width;
        if (!suffix.empty()) {
            for (auto& s : restore)
                head.push_back({s.p, remap(s.h, root, d)});
            z = BT{head} + splice(suffix, root, d, depth - level, z);
        } else {
            need(!restore.empty());
            for (int p = 0; p < len(restore) - 1; ++p)
                head.push_back({restore[p].p, remap(restore[p].h, root, d)});
            auto& s = restore.back();
            head.push_back({s.p, splice(s.h, root, d, depth - level - 1, z)});
            z = BT{head};
        }
    }
    return splice(t, 0, 0, depth, z);
}

struct Chain {
    Y levels; // strictly decreasing, last is the pure endpoint
    Ids counts;

    bool legal() const {
        if (len(levels) != len(counts) + 1 || levels.back() < 1)
            return false;
        for (int i = 0; i < len(counts); ++i)
            if (levels[i] <= levels[i + 1] || counts[i] <= 0)
                return false;
        return true;
    }
    int length() const {
        if (len(counts) >= 14)
            too_big();
        int leaves = 1 << len(counts);
        long long size = 7 + 2 * leaves;
        for (int i = 0; i < len(counts); ++i)
            size += 3LL * counts[i] * (leaves >> i);
        if (size > MaxChainLength)
            return MaxChainLength + 1;
        return static_cast<int>(size);
    }
    Tiers encode() const {
        need(legal());
        Y values;
        int depth = 0;
        for (int i = 0; i < len(counts); ++i) {
            depth += counts[i];
            if (depth > MaxNesting)
                too_big();
            for (int j = 0; j < counts[i]; ++j) {
                values.push_back(levels[i]);
                values.emplace_back(0);
            }
        }
        values.push_back(levels.back());
        BT h;
        for (int i = depth; i >= 1; --i) {
            Col c = bare(i);
            c.push_back({0, std::move(h)});
            h.clear();
            h.push_back(std::move(c));
        }
        return {BT{Col{}, Col{{0, std::move(h)}}}, std::move(values)};
    }
    static std::optional<Chain> readBT(const Tiers& t) {
        auto& b = t.shape;
        if (len(b) != 2 || !b[0].empty() || len(b[1]) != 1 || b[1][0].p != 0)
            return {};
        Chain plan;
        auto h = &b[1][0].h;
        int z = 1, i = 0;
        while (!h->empty()) {
            if (len(*h) != 1 || h->front().size() != 2 || h->front()[0] != Slot{z, {}} ||
                h->front()[1].p != 0 || t.levels.at(i + 1) != 0)
                return {};
            auto& level = t.levels.at(i);
            if (plan.levels.empty() || plan.levels.back() != level) {
                plan.levels.push_back(level);
                plan.counts.push_back(0);
            }
            ++plan.counts.back();
            h = &h->front()[1].h;
            i += 2;
            ++z;
        }
        plan.levels.push_back(t.levels.at(i));
        if (!plan.legal() || plan.encode() != t)
            return {};
        return plan;
    }
    static std::optional<Chain> readY(const Y& y) {
        if (len(y) < 9 || y[0] != 1)
            return {};
        Ids cuts;
        for (int i = 1; i < len(y); ++i)
            if (y[i] < y[i - 1])
                cuts.push_back(i);
        if (cuts.empty() || cuts[0] != 4 || !std::has_single_bit(cuts.size()))
            return {};
        Chain plan{{y[1] - 2}, {}};
        int total = 0;
        for (int i = 1; i < len(cuts); i *= 2) {
            plan.levels.push_back(y[cuts[i]] - 4);
            int width = cuts[i] - cuts[i - 1] - 2;
            if (width % 3 || width / 3 <= total || width / 3 > MaxNesting)
                return {};
            plan.counts.push_back(width / 3 - total);
            total = width / 3;
        }
        if (!plan.legal() || len(plan.counts) >= 14 || plan.length() != len(y))
            return {};
        return plan;
    }
};
struct Calculator {
    std::map<std::pair<int, N>, Matrix> cache;
    // Complete the roots in reverse, using P_s only on the suffix at hand.
    Y extendRows(const Y& seq, Y v) {
        for (auto it = seq.rbegin(); it != seq.rend(); ++it) {
            int size = len(v) + 1;
            auto key = std::pair{size, *it};
            if (!cache.contains(key))
                cache.emplace(key, rowWeights(size, *it));
            auto& mat = cache.at(key);
            Y src = Y{1} + v;
            v.assign(size, N(0));
            for (int i = 0; i < size; ++i)
                for (int j = 0; j <= i; ++j)
                    v[i] += mat[i][j] * src[j];
        }
        return v;
    }
    Y direct(const Y& x) { return extendRows(x, {1}); }
    Y word(const Chain& plan) {
        const int m = len(plan.counts);
        const int size = plan.length();
        if (size > MaxChainLength)
            too_big();
        const N& d = plan.levels.front();
        N a = 1 + (d + 1) * (d + 2) * (d + 6) / 6;
        Y out{1, d + 2, a, a + 1};
        out.reserve(size);
        long long bits = 0;
        auto add = [&](const N& x) {
            need(x > 0);
            int b = boost::multiprecision::msb(x) + 1;
            bits += b;
            if (bits > 6500000 || b > MaxDigits * 4)
                too_big();
            out.push_back(x);
        };
        for (int k = 0; k < (1 << m); ++k) {
            Y stack;
            for (int i = m - 1; i >= 0; --i)
                if (k & (1 << i))
                    stack.push_back(plan.levels[i + 1]);
            int r = len(stack), groups = 1 + std::countr_zero(static_cast<unsigned>(k + 1));
            N start = direct(Y{0} + stack).back(), shift = 0, x = 0;
            add(start);
            for (int i = 0; i < groups; ++i) {
                int j = r - i;
                auto& t = j == r ? d : stack[j];
                Y after = j == r ? Y{} : direct(sub(stack, j + 1));
                auto v = extendRows(Y{0} + take(stack, j) + Y{t}, after + Y{1, 1});
                x = v[v.size() - 2];
                N y = v.back(), sum = 2;
                for (auto& c : after)
                    sum += c;
                N z = 2 * y - x - (t - 1) * sum;
                int n = i == m ? 1 : plan.counts[i];
                for (int h = 0; h < n; ++h) {
                    add(shift + x);
                    add(shift + y);
                    add(shift + z);
                    shift += z - start;
                }
            }
            if (k + 1 == (1 << m))
                add(shift + x + 1);
            else {
                int j = r + 1 - groups;
                auto v = direct(sub(stack, j));
                v.push_back(v.back() + 1);
                add(shift + extendRows(Y{0} + take(stack, j), std::move(v)).back());
            }
        }
        need(len(out) == size, "Chain length mismatch");
        return out;
    }
};
} // namespace

Tiers parseBranches(std::string_view text) {
    size_t pos = 1;
    Y parts;
    valid(text.size() > 1, "BT_LIMIT");
    while (pos < text.size()) {
        valid(text[pos++] == '[', "BT_PATH");
        auto begin = pos;
        N n = 0;
        while (pos < text.size() && text[pos] >= '0' && text[pos] <= '9') {
            if (pos - begin >= MaxDigits)
                too_big();
            n = n * 10 + (text[pos++] - '0');
        }
        valid(pos > begin && pos < text.size() && text[pos++] == ']', "BT_PATH");
        parts.push_back(n);
        if (parts.size() > 1024)
            too_big();
    }
    Chain plan;
    auto d = parts.at(0);
    int k = 1;
    for (; k < len(parts) && k <= d; ++k)
        if (parts[k] != 0) {
            plan.levels.push_back(d + 2 - k);
            plan.counts.push_back(small(parts[k], MaxNesting));
        }
    plan.levels.push_back(d + 2 - k);
    auto code = plan.encode();
    if (k == len(parts))
        return code;
    auto t = code.materialize();
    for (; k < len(parts); ++k)
        t = branch(t, small(parts[k], MaxNesting));
    return Tiers::of(t);
}

bool chainShortcut(Y& y, Tiers& b, bool fromBT) {
    if (fromBT) {
        auto chain = Chain::readBT(b);
        if (!chain || chain->length() < ShortcutAt)
            return false;
        y = Calculator{}.word(*chain);
        auto check = Chain::readY(y);
        need(check && check->encode() == b, "Pure chain inverse mismatch");
    } else {
        if (len(y) < ShortcutAt)
            return false;
        auto chain = Chain::readY(y);
        if (!chain || Calculator{}.word(*chain) != y)
            return false;
        b = chain->encode();
        auto check = Chain::readBT(b);
        need(check && Calculator{}.word(*check) == y, "Pure chain forward mismatch");
    }
    return true;
}
} // namespace btbms::detail
