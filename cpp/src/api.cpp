#include "btbms.hpp"
#include "chain.hpp"
#include "convert.hpp"

namespace btbms {
using namespace detail;
namespace {
struct Reset {
    Reset() { work = {}; }
    ~Reset() { work = {}; }
};
// See PROOF §14. The missing interval moves with its upper endpoint
// on the Y -> BT pass and with the lower endpoint on the reverse pass.
void describe(const Records& r, Result& out) {
    for (auto& col : r)
        out.record_count += col.size();
    if (r.size() > 256 || out.record_count > 2048)
        return;
    std::size_t bytes = 0;
    for (std::size_t j = 0; j < r.size(); ++j) {
        bool first = true;
        for (auto& [q, h] : r[j]) {
            std::string path;
            for (auto& [p, d] : h.path) {
                path += '(' + std::to_string(p) + ',' + d.str() + ')';
                if (bytes + path.size() > 262144) {
                    out.records.clear();
                    return;
                }
            }
            bytes += path.size();
            out.records.push_back({static_cast<std::size_t>(q), j, std::move(path), first});
            first = false;
        }
    }
}
Tiers fromY(const Y& y, Result& out) {
    auto r = read_records(y); // native Y validation
    describe(r, out);
    Gaps gaps(levels(r), false);
    Y representative = y;
    if (!gaps.cuts.empty()) {
        relabel(r, [&](const N& d) { return gaps.image.at(d); });
        representative = write_records(r);
        need(read_records(representative) == r, "Record reconstruction failed");
    }
    auto result = Tiers::of(predict(representative));
    if (!gaps.cuts.empty())
        relabel(result, [&](const N& x) { return gaps.expand(x); });
    return result;
}
Y fromBT(const Tiers& input) {
    auto small = input;
    Gaps gaps(std::set<N>(input.levels.begin(), input.levels.end()), true);
    if (!gaps.cuts.empty())
        relabel(small, [&](const N& d) { return gaps.image.at(d); });
    auto t = small.materialize();
    valid(standard(t), "BT_STANDARD");
    need(Tiers::of(t) == small, "BT compression changed a retained slot");
    auto y = invert(t);
    if (gaps.cuts.empty())
        return y;
    auto r = read_records(y);
    relabel(r, [&](const N& d) { return gaps.expand(d); });
    auto result = write_records(r);
    need(read_records(result) == r, "Expanded Y records changed");
    return result;
}
std::string quote(std::string_view v) {
    std::string s = "\"";
    for (unsigned char c : v) {
        if (c < 32)
            s += ' ';
        else {
            if (c == '"' || c == '\\')
                s += '\\';
            s += char(c);
        }
    }
    return s + '"';
}
std::string error(std::string_view msg) {
    return "{\"ok\":false,\"error\":" + quote(msg) + "}";
}
} // namespace
Result convert(Direction direction, std::string_view input) {
    Reset reset;
    Result result;
    Y y;
    Tiers table;
    const bool bt = direction == Direction::from_bt;
    if (bt)
        table = Tiers::parse(input);
    else
        y = parseY(input);
    result.by_chain = chainShortcut(y, table, bt);
    if (!result.by_chain) {
        if (!bt) {
            if (len(y) > MaxLength)
                too_big();
            table = fromY(y, result);
            need(fromBT(table) == y, "Y round trip failed");
        } else {
            y = fromBT(table);
            need(fromY(y, result) == table, "BT round trip failed");
        }
    }
    N n = table.size();
    constexpr int maxPrintedAtoms = 12000;
    bool compact = n > maxPrintedAtoms;
    auto shortForm = table.format();
    result.y = printY(y);
    result.bt = compact ? shortForm : printBT(table.materialize());
    result.compact_bt = std::move(shortForm);
    result.columns = std::to_string(table.shape.size());
    result.atoms = n.str();
    result.length = y.size();
    result.compressed = compact;
    return result;
}
std::string json(Direction direction, std::string_view input, bool compact) noexcept {
    try {
        auto r = convert(direction, input);
        if (compact)
            r.bt = r.compact_bt;
        std::string links = "[";
        for (auto& a : r.records) {
            if (links.size() > 1)
                links += ',';
            links += "[" + std::to_string(a.source) + "," + std::to_string(a.target) + "," +
                     quote(a.address) + "," + (a.primary ? "true" : "false") + "]";
        }
        links += ']';
        return "{\"ok\":true,\"roundtrip\":true,\"proof_status\":\"draft\",\"exact\":false,\"y\":" +
               quote(r.y) + ",\"bt\":" + quote(r.bt) + ",\"compact_bt\":" + quote(r.compact_bt) +
               ",\"length\":" + std::to_string(r.length) + ",\"columns\":" + quote(r.columns) +
               ",\"atoms\":" + quote(r.atoms) + ",\"compressed\":" + (r.compressed ? "true" : "false") +
               ",\"method\":" + (r.by_chain ? "\"chain\"" : "\"general\"") +
               ",\"record_count\":" + std::to_string(r.record_count) + ",\"records\":" + links + "}";
    } catch (const std::invalid_argument& e) {
        return error(e.what());
    } catch (const std::length_error&) {
        return error("RESOURCE_LIMIT");
    } catch (const std::bad_alloc&) {
        return error("RESOURCE_LIMIT");
    } catch (const std::exception& e) {
        return error(std::string("CHECK_FAILED: ") + e.what());
    } catch (...) {
        return error("CHECK_FAILED");
    }
}
} // namespace btbms
