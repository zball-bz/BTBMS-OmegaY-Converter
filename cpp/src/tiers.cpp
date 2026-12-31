#include "chain.hpp"
#include <cctype>

namespace btbms::detail {
namespace {
struct Parser {
    std::string s;
    int pos = 0;
    int count = 0;
    Y levels;
    char peek() const { return pos < len(s) ? s[pos] : '\0'; }
    bool eat(char c) {
        if (peek() != c)
            return false;
        ++pos;
        return true;
    }
    void expect(char c) { valid(eat(c), "BT_SYNTAX@" + std::to_string(pos + 1)); }
    N number() {
        valid(peek() >= '1' && peek() <= '9', "BT_NUMBER@" + std::to_string(pos + 1));
        int start = pos;
        N n = 0;
        while (peek() >= '0' && peek() <= '9') {
            if (pos - start >= MaxDigits)
                too_big();
            n = n * 10 + int(s[pos++] - '0');
        }
        return n;
    }
    N run(const N& host) {
        N d = 0;
        while (peek() == '(') {
            int start = pos;
            ++pos;
            if (peek() == '0' || number() != host || !eat(',') || number() != host || !eat(')')) {
                pos = start;
                break;
            }
            if (eat('{')) {
                d += number();
                expect('}');
            } else
                ++d;
        }
        return d;
    }
    BT forest(Y stack, N next) {
        Frame frame;
        BT out;
        while (eat('(')) {
            Col c;
            if (!eat('0')) {
                do {
                    int at = pos;
                    N p = number();
                    auto it = std::lower_bound(stack.begin(), stack.end(), p);
                    valid(it != stack.end() && *it == p, "BT_PARENT@" + std::to_string(at + 1));
                    auto rank = static_cast<int>(it - stack.begin());
                    BT h;
                    int slot = len(levels);
                    levels.push_back(0);
                    if (++count > MaxAtoms)
                        too_big();
                    if (eat('^')) {
                        N d = run(next);
                        if (peek() == '(')
                            h = forest(stack + Y{next}, next + d + 1);
                        valid(d || !h.empty(), "BT_HEIGHT@" + std::to_string(pos + 1));
                        levels[slot] = d + !h.empty();
                    }
                    c.push_back({rank, std::move(h)});
                } while (eat(','));
            } else if (++count > MaxAtoms)
                too_big();
            expect(')');
            out.push_back(std::move(c));
            stack.push_back(next++);
        }
        return out;
    }
};
BT extract(const BT& f, Ids stack, Y& levels, int n) {
    Frame frame;
    BT shape;
    for (auto& c : f) {
        int x = len(stack);
        Col u;
        auto dCol = bare(x, x);
        for (auto& [p, h] : c) {
            need(p >= 0 && p < x && stack.at(p) >= 0, "Removed or invalid parent");
            int d = 0;
            while (d < len(h) && h[d] == dCol)
                ++d;
            levels.emplace_back(d + (d < len(h)));
            BT tail;
            if (d < len(h)) {
                Ids inner = stack;
                inner.push_back(n);
                inner.resize(x + 1 + d, -1);
                tail = extract(sub(h, d), std::move(inner), levels, n + 1);
            }
            u.push_back({stack[p], std::move(tail)});
        }
        stack.push_back(n++);
        shape.push_back(std::move(u));
    }
    return shape;
}
BT unpack(const BT& f, Ids stack, int n, const Y& levels, int& k) {
    Frame frame;
    BT out;
    for (auto& c : f) {
        Col v;
        for (auto& [p, h] : c) {
            int d = small(levels.at(k++) - !h.empty());
            BT height(d, bare(n, n));
            if (!h.empty())
                append(height, unpack(h, stack + Ids{n}, n + 1 + d, levels, k));
            v.push_back({stack.at(p), std::move(height)});
        }
        out.push_back(std::move(v));
        stack.push_back(n++);
    }
    return out;
}
void show(const BT& f, Y stack, N n, const Y& levels, int& k, std::string& out) {
    for (auto& c : f) {
        out += '(';
        if (c.empty())
            out += '0';
        for (int j = 0; j < len(c); ++j) {
            if (j)
                out += ',';
            auto& [p, h] = c[j];
            out += stack.at(p).str();
            N d = levels.at(k++) - !h.empty();
            need(d >= 0);
            if (d || !h.empty())
                out += '^';
            if (d) {
                std::string s = n.str();
                out += '(' + s + ',' + s + ')';
                if (d > 1)
                    out += '{' + d.str() + '}';
            }
            if (!h.empty())
                show(h, stack + Y{n}, n + d + 1, levels, k, out);
            if (out.size() > 1024 * 1024)
                too_big();
        }
        out += ')';
        stack.push_back(n++);
    }
}
} // namespace
Tiers Tiers::parse(std::string_view input) {
    Parser p;
    p.s = clean(input);
    std::erase_if(p.s, [](unsigned char c) { return std::isspace(c) != 0; });
    if (p.s.empty() || p.s == "∅" || p.s == "[]")
        return {};
    valid(p.s != "(0)(1^(2,2)(3))", "BT_LIMIT");
    if (p.s.front() == 'M' || p.s.front() == 'm')
        return parseBranches(p.s);
    auto f = p.forest({}, 1);
    valid(p.pos == len(p.s), "BT_SYNTAX@" + std::to_string(p.pos + 1));
    return {std::move(f), std::move(p.levels)};
}
Tiers Tiers::of(const BT& b) {
    Tiers t;
    t.shape = extract(b, {}, t.levels, 0);
    return t;
}
BT Tiers::materialize() const {
    if (size() > MaxAtoms)
        too_big();
    int k = 0;
    BT t = unpack(shape, {}, 0, levels, k);
    need(k == len(levels));
    return t;
}
N Tiers::size() const {
    N count = 0;
    int k = 0;
    auto rec = [&](auto&& visit, const BT& f) -> void {
        for (auto& c : f) {
            if (c.empty())
                ++count;
            for (auto& s : c) {
                count += 1 + 2 * (levels.at(k++) - !s.h.empty());
                if (!s.h.empty())
                    visit(visit, s.h);
            }
        }
    };
    rec(rec, shape);
    return count;
}
std::string Tiers::format() const {
    if (shape.empty())
        return "∅";
    int k = 0;
    std::string out;
    show(shape, {}, 1, levels, k, out);
    return out;
}

Gaps::Gaps(std::set<N> used, bool bt) {
    used.insert(0);
    used.insert(1);
    N prev = 0, y = 0;
    for (auto& v : used) {
        N gap = v - prev;
        if (gap > 2) {
            cuts.emplace_back(y + (bt ? 2 : 1), gap - 2);
            gap = 2;
        }
        y += gap;
        image.emplace(v, y);
        prev = v;
    }
}
N Gaps::expand(const N& x) const {
    N result = x;
    for (auto& [i, d] : cuts) {
        if (i > x)
            break;
        result += d;
    }
    return result;
}
std::set<N> levels(const Records& a) {
    std::set<N> u{0, 1};
    for (auto& row : a)
        for (auto& [q, h] : row)
            for (auto& [p, d] : h.path)
                u.insert(d);
    return u;
}
void relabel(Records& a, const std::function<N(const N&)>& fn) {
    for (auto& row : a)
        for (auto& [q, h] : row)
            for (auto& [p, d] : h.path)
                d = fn(d);
}
void relabel(Tiers& t, const std::function<N(const N&)>& fn) {
    for (auto& d : t.levels)
        d = fn(d);
}
} // namespace btbms::detail
