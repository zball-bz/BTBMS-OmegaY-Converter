// Original weak-magma omega-Y mountain (no extraction).
// Build in increasing ordinal-row order to support huge input values without
// either deforming the diagram or building all the upper rows first.
#include "btbms.hpp"
#include "native.hpp"

namespace btbms {
namespace {
using detail::N;
using detail::need;
using detail::V;
using Height = MountainRow;

// The larger exponent in the first unequal term is the highest coefficient
// where the two ordinals differ. Equal rows give a successor step.
int jump(const Height& a, const Height& b) {
    std::size_t i = 0;
    while (i < a.size() && i < b.size() && a[i] == b[i])
        ++i;
    int d = -1;
    if (i < a.size())
        d = a[i].first;
    if (i < b.size())
        d = std::max(d, b[i].first);
    return d + 1;
}
Height raise(Height r, int degree) {
    while (!r.empty() && r.back().first < degree)
        r.pop_back();
    if (!r.empty() && r.back().first == degree)
        ++r.back().second;
    else
        r.emplace_back(degree, 1);
    return r;
}

struct Cell {
    int row;
    N value;
    int left;
};
struct Next {
    int column;
    int parent;
    int offset;
};
constexpr int MaxColumns = 256;
constexpr size_t MaxRows = 320;
constexpr size_t MaxCells = 4096;
constexpr size_t MaxText = 384 * 1024;

struct Builder {
    Mountain out;
    V<V<Cell>> columns;
    std::map<Height, V<Next>> pending;
    size_t cells = 0, bytes = 0;

    // All earlier cells at or below the current level are already known.
    // When a candidate is too large, the next ceiling is the candidate's
    // own row, which can be strictly below the original one.
    Next findParent(int x) const {
        int at = x, i = detail::len(columns.at(x)) - 1;
        auto& value = columns[x][i].value;
        while (at > 0) {
            const Cell& current = columns[at][i];
            int p = i == 0 ? at - 1 : current.left;
            need(p >= 0 && p < at, "Missing mountain parent");
            const auto& candidates = columns[p];
            auto after = std::upper_bound(candidates.begin(), candidates.end(), current.row,
                                          [](int r, const Cell& a) { return r < a.row; });
            need(after != candidates.begin());
            int k = static_cast<int>(after - candidates.begin()) - 1;
            if (candidates[k].value < value)
                return {x, p, k};
            at = p;
            i = k;
        }
        throw std::logic_error("No strictly smaller left value");
    }
    void schedule(int j) {
        const auto& from = columns[j].back();
        if (from.value == 1)
            return;
        Next node = findParent(j);
        const auto& right = out.rows[from.row];
        const auto& left = out.rows[columns[node.parent][node.offset].row];
        pending[raise(right, jump(right, left))].push_back(node);
    }
    Mountain build(const detail::Y& y) {
        out.original_columns = y.size();
        if (y.empty())
            return std::move(out);
        out.rows.emplace_back();
        for (int j = 0; j < std::min(MaxColumns, detail::len(y)); ++j) {
            auto s = y[j].str();
            if (bytes + s.size() > MaxText)
                break;
            bytes += s.size();
            columns.push_back({{0, y[j], -1}});
            out.columns.push_back({{std::move(s), 0, -1, -1}});
            ++cells;
        }
        for (int j = 0; j < detail::len(columns); ++j)
            schedule(j);
        while (!pending.empty()) {
            const auto& [height, marks] = *pending.begin();
            if (out.rows.size() == MaxRows || cells + marks.size() > MaxCells)
                break;
            // Commit the whole row or none of it. Missing branches at the
            // budget boundary must never masquerade as terminal values.
            V<N> values;
            V<std::string> display;
            size_t text = 0;
            for (const auto& n : marks) {
                N diff = columns[n.column].back().value - columns[n.parent][n.offset].value;
                need(diff > 0, "Non-positive mountain difference");
                auto word = diff.str();
                text += word.size();
                if (text + bytes > MaxText)
                    break;
                display.push_back(std::move(word));
                values.push_back(std::move(diff));
            }
            if (text + bytes > MaxText)
                break;
            int r = detail::len(out.rows);
            out.rows.push_back(height);
            cells += marks.size();
            bytes += text;
            for (int i = 0; i < detail::len(marks); ++i) {
                const auto& n = marks[i];
                int pr = columns[n.parent][n.offset].row;
                out.columns[n.column].push_back({std::move(display[i]), r, n.parent, pr});
                columns[n.column].push_back({r, std::move(values[i]), n.parent});
            }
            for (auto& n : marks)
                schedule(n.column);
            pending.erase(pending.begin());
        }
        out.more_rows = !pending.empty();
        return std::move(out);
    }
};

std::string point(int col, int row) {
    return "[" + std::to_string(col) + "," + std::to_string(row) + "]";
}
} // namespace
Mountain mountain(std::string_view y) {
    return Builder{}.build(detail::parseY(y));
}

std::string mountain_json(std::string_view y) noexcept {
    try {
        auto graph = mountain(y);
        std::string data = "{\"ok\":true,\"originalColumns\":" + std::to_string(graph.original_columns) +
                           ",\"moreRows\":" + (graph.more_rows ? "true" : "false") + ",\"rows\":[";
        for (int i = 0; i < detail::len(graph.rows); ++i) {
            if (i)
                data += ',';
            data += '[';
            for (auto [power, count] : graph.rows[i]) {
                if (data.back() != '[')
                    data += ',';
                data += point(power, count);
            }
            data += ']';
        }
        data += "],\"columns\":[";
        for (int j = 0; j < detail::len(graph.columns); ++j) {
            if (j)
                data += ',';
            data += '[';
            int below = -1;
            for (auto& cell : graph.columns[j]) {
                if (below >= 0)
                    data += ',';
                data += "{\"value\":\"" + cell.value + "\",\"row\":" + std::to_string(cell.row) +
                        ",\"left\":" + (below < 0 ? "null" : point(cell.left_column, cell.left_row)) +
                        ",\"right\":" + (below < 0 ? "null" : point(j, below)) + "}";
                below = cell.row;
            }
            data += ']';
        }
        return data + "]}";
    } catch (const std::invalid_argument& e) {
        return std::string("{\"ok\":false,\"error\":\"") + e.what() + "\"}";
    } catch (const std::length_error&) {
        return "{\"ok\":false,\"error\":\"RESOURCE_LIMIT\"}";
    } catch (...) {
        return "{\"ok\":false,\"error\":\"MOUNTAIN_FAILED\"}";
    }
}
} // namespace btbms
