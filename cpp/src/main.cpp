#include "btbms.hpp"
#include <iostream>
#include <string>
#include <string_view>
using btbms::Direction;

namespace {
std::string explain(std::string_view code) {
    const auto split = code.find('@');
    auto kind = code.substr(0, split);
    std::string pos = split == std::string_view::npos ? "" : std::string(code.substr(split + 1));
    if (kind == "BT_LIMIT")
        return "M 是严格上界，请输入更小的标准 BTBMS 表。";
    if (kind == "BT_PATH")
        return "基本列路径应写作 M[2][1][1]，各支号均为非负整数。";
    if (kind == "BT_STANDARD")
        return "该表不是严格低于 M 的标准 BTBMS 表。";
    if (kind == "BT_PARENT")
        return "第 " + pos + " 个字符处的父号不指向可见的早列。";
    if (kind == "BT_NUMBER" || kind == "BT_HEIGHT" || kind == "BT_SYNTAX")
        return "请检查第 " + pos + " 个字符附近的 BTBMS 写法。";
    if (kind == "Y_BOUND")
        return "第 " + pos + " 个数超过 ω-Y 的返回上界。";
    if (kind == "Y_FIRST")
        return "非空 ω-Y 词应以 1 开始。";
    if (kind == "Y_NUMBER")
        return "第 " + pos + " 个字符处需要正整数。";
    if (kind == "Y_POSITIVE")
        return "第 " + pos + " 个数不是正整数。";
    if (kind == "RESOURCE_LIMIT")
        return "该输入的展开量超出本版本的计算预算。";
    return std::string(code);
}
} // namespace
int main(int argc, char** argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--batch") {
        // One direction and one input per line, tab separated. Failures
        // are per-row JSON responses, not a failed batch.
        std::string row;
        while (std::getline(std::cin, row)) {
            auto i = row.find('\t');
            auto op = row.substr(0, i);
            if (i != std::string::npos && op == "mountain") {
                std::cout << btbms::mountain_json(row.substr(i + 1)) << std::endl;
                continue;
            }
            if (i == std::string::npos || (op != "y" && op != "bt")) {
                std::cout << "{\"ok\":false,\"error\":\"DIRECTION\"}" << std::endl;
                continue;
            }
            std::cout << btbms::json(op == "y" ? Direction::from_y : Direction::from_bt,
                                     row.substr(i + 1))
                      << std::endl;
        }
        return 0;
    }
    auto help = []() {
        std::cout
            << "BTBMS <-> weak omega-Y  |  rank proof: draft\n"
               "Usage: btbms (general|general-bt|pair-y|pair-bt) INPUT [--compact] [--json]\n"
               "       btbms mountain WORD    # native omega-Y diagram (JSON)\n"
               "       btbms --batch   # y, bt or mountain, then a tab and an input per line\n"
               "Examples:\n  btbms general '1,4,17,18,2,6,23,38,43'\n"
               "  btbms general-bt '(0)(1^(2,2)(2,2))'\n  btbms general-bt 'M[2][1][1]' --compact\n";
    };
    if (argc == 2 && std::string_view(argv[1]) == "--help") {
        help();
        return 0;
    }
    if (argc < 3) {
        help();
        return 2;
    }
    std::string op = argv[1];
    if (op == "mountain") {
        if (argc > 4 || (argc == 4 && std::string_view(argv[3]) != "--json")) {
            help();
            return 2;
        }
        auto data = btbms::mountain_json(argv[2]);
        std::cout << data << '\n';
        return data.starts_with("{\"ok\":true") ? 0 : 1;
    }
    bool compact = op == "pair-bt" || op == "pair-y", asJson = false;
    Direction dir;
    if (op == "general" || op == "pair-y" || op == "y")
        dir = Direction::from_y;
    else if (op == "general-bt" || op == "pair-bt" || op == "bt")
        dir = Direction::from_bt;
    else {
        help();
        return 2;
    }
    for (int j = 3; j < argc; ++j) {
        std::string_view arg = argv[j];
        if (arg == "--compact")
            compact = true;
        else if (arg == "--json")
            asJson = true;
        else {
            help();
            return 2;
        }
    }
    if (asJson) {
        auto output = btbms::json(dir, argv[2], compact);
        std::cout << output << '\n';
        return output.starts_with("{\"ok\":true") ? 0 : 1;
    }
    try {
        auto x = btbms::convert(dir, argv[2]);
        std::cout << x.y << "  ↔  " << (compact ? x.compact_bt : x.bt) << '\n';
    } catch (const std::exception& e) {
        std::cerr << explain(e.what()) << '\n';
        return 1;
    }
}
