#include "btbms.hpp"
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using btbms::convert;
using D = btbms::Direction;
int checks = 0;
void check(bool condition, const std::string& message) {
    if (!condition)
        throw std::runtime_error(message);
    ++checks;
}
void pair(const std::string& y, const std::string& b) {
    const auto a = convert(D::from_y, y), z = convert(D::from_bt, b);
    check((a.bt == b || a.compact_bt == b) && a.y == y, "Forward: " + y);
    check(z.y == y && a.bt == z.bt && a.compact_bt == z.compact_bt, "Reverse: " + b);
    check(a.atoms == z.atoms && a.length == z.length && a.columns == z.columns, "Metadata");
    check(a.record_count == z.record_count, "Records");
}
void invalid(D origin, const std::string& text, std::string_view expected) {
    auto result = btbms::json(origin, text);
    check(result.starts_with("{\"ok\":false,") && result.find(expected) != std::string::npos,
          "Unexpected result for " + text + ": " + result);
}
} // namespace
int main() {
    try {
        pair("∅", "∅");
        pair("1", "(0)");
        pair("1,2", "(0)(1)");
        pair("1,2,4", "(0)(1,1)");
        // The moved threshold (3,0) exceeds every address at position 2.
        pair("1,2,4,8", "(0)(1,1,1)");
        pair("1,2,4,8,16", "(0)(1,1,1,1)");
        invalid(D::from_y, "1,2,4,8,17", "Y_BOUND@5");
        pair("1,2,4,1,1", "(0)(1,1)(0)(0)");
        pair("1,3,8,9,2,5,13,21,25", "(0)(1^(2,2))");
        pair("1,4,17,18,2,6,23,38,43", "(0)(1^(2,2){2})");
        pair("1,4,5,2,6,9,17,13,5,16,26,61,54,82,93", "(0)(1^(2,2)(2,1),1^(2))(2^(3,2))");
        pair("1,4,17,15,54,55,2,6,23,21,75,129,134,4,10,33,31,106,181,192",
             "(0)(1^(2,2)(2,1),1^(2,2)(2))(2^(3,3)(3,1),2^(3,3),2^(3,2,2))");
        pair("1,3,8,9,2,5,13,21,25,4,9,22,35,41,18,8,17,39,61,71,32,17,38,38",
             "(0)(1^(2,2))(2,2,2)(1^(4,1),1,1)(4^(5,1),4,1)");
        pair("1,1000002,2000004,2000004", "(0)(1^(2,2){999999}(2,1),1^(2,2){999999},1)(2^(3,3){999999}(3,"
                                          "1),2)(2^(4,4){999999}(4,1),2)");
        pair("1,123456789123456789123456789123456789",
             "(0)(1^(2,2){123456789123456789123456789123456786}(2))");
        const auto first = convert(D::from_y, "  [1， 4 17,18，2，6,23,38,43] ");
        check(first.record_count == 10 && first.length == 9 && first.atoms == "6" && first.columns == "2",
              "Audit counts");
        check(first.records.at(7).address == "(4,2)(5,1)" && !first.records.at(7).primary,
              "Nested address");
        check(first.bt == convert(D::from_bt, "（0）（1^（2，2）{2}）").bt, "Fullwidth notation");
        check(first.bt == convert(D::from_bt, "M[1]").bt, "M[1]");
        check(convert(D::from_bt, "M[0][0][2]").y == "1,1,1", "Zero branch");
        check(convert(D::from_bt, "M[0][1][2]").y == "1,3,4,2,5,8,9,12,15,16", "After the pure endpoint");
        auto high = convert(D::from_bt, "M[9][1][1][1][1][1][1][1][1][1]");
        check(high.by_chain && high.length == 4097 && high.y.ends_with(",156995331561849") &&
                  high.atoms == "112",
              "Chain endpoint");
        check(convert(D::from_y, high.y).compact_bt == high.compact_bt, "Chain verification");
        const auto example = btbms::mountain("1,4,18,48,32");
        using R = btbms::MountainRow;
        check(example.rows == std::vector<R>{{},
                                             {{0, 1}},
                                             {{0, 2}},
                                             {{0, 3}},
                                             {{1, 1}},
                                             {{1, 1}, {0, 1}},
                                             {{1, 2}},
                                             {{2, 1}},
                                             {{2, 1}, {0, 1}}},
              "Mountain ordinal row order");
        check(!example.more_rows && example.columns.size() == 5 && example.columns[4].size() == 8,
              "Full mountain");
        auto& jump = example.columns[3][4];
        check(jump.value == "2" && jump.row == 4 && jump.left_column == 1 && jump.left_row == 1 &&
                  example.columns[3][3].value == "5",
              "5 - 3 at omega");
        auto& last = example.columns[4].back();
        check(last.value == "1" && last.row == 8 && last.left_column == 1 && last.left_row == 7,
              "Parent below omega^2 + 1");
        auto raw = btbms::mountain("1,4,8,18,48,32");
        check(raw.columns.size() == 6 && raw.rows.back() == R{{4, 1}},
              "A raw mountain need not be a standard word");
        auto longRows = btbms::mountain("1,1000003,1000004");
        check(longRows.more_rows && longRows.rows.size() == 320 &&
                  longRows.columns[1][1].value == "1000002",
              "Large row prefix");
        auto big = btbms::mountain("1,123456789123456789123456789");
        check(big.columns[1][1].value == "123456789123456789123456788", "Exact mountain arithmetic");
        check(btbms::mountain("∅").columns.empty() && btbms::mountain("1").rows == std::vector<R>{{}},
              "Trivial mountain");
        invalid(D::from_y, "2,1", "Y_FIRST");
        invalid(D::from_y, "1,,2", "Y_NUMBER");
        invalid(D::from_y, "1,0", "Y_POSITIVE");
        invalid(D::from_y, "1,2,4,5,8", "Y_BOUND@5");
        invalid(D::from_bt, "(0)(1^(2,2)(3))", "BT_LIMIT");
        invalid(D::from_bt, "(0)(2)", "BT_PARENT");
        invalid(D::from_bt, "(0)(1^)", "BT_HEIGHT");
        invalid(D::from_bt, "(0)(1)(1,1)", "BT_STANDARD");
        invalid(D::from_bt, "(0)(1,1,1)(2,1)(3^(4,4)(4))", "BT_STANDARD");
        invalid(D::from_bt, "M[-4]", "BT_PATH");
        invalid(D::from_bt, "M[21][1][1][1][1][1][1][1][1][1][1][1][1][1][1]", "RESOURCE_LIMIT");
        std::cout << checks << " checks passed\n";
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
