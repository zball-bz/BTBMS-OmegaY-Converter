// Read the repository's uncompressed two-column .tsv format from stdin.
// Never used by the converter or by the browser.
#include "btbms.hpp"
#include <iostream>

int main(int argc, char** argv) {
    bool both = argc > 1 && std::string_view(argv[1]) == "--both";
    using D = btbms::Direction;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::string line;
    int rows = 0;
    try {
        while (std::getline(std::cin, line)) {
            const auto k = line.find('\t');
            if (k == std::string::npos)
                throw std::runtime_error("Bad TSV");
            auto y = k ? line.substr(0, k) : "∅";
            auto bt = line.substr(k + 1);
            auto a = btbms::convert(D::from_y, y);
            if (a.y != y || a.compact_bt != bt)
                throw std::runtime_error("Y -> BT mismatch");
            if (both) {
                auto b = btbms::convert(D::from_bt, bt);
                if (b.y != y || b.compact_bt != bt)
                    throw std::runtime_error("BT -> Y mismatch");
            }
            ++rows;
        }
    } catch (const std::exception& e) {
        std::cerr << "row " << rows + 1 << ": " << e.what() << '\n' << line << '\n';
        return 1;
    }
    std::cout << rows << '\n';
}
