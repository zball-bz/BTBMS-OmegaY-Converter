#pragma once
#include <cstddef>
#include <string>
#include <string_view>
#include <utility>
#include <vector>
namespace btbms {
enum class Direction { from_y, from_bt };
struct RecordLink {
    std::size_t source, target; // zero-based Y column indices
    std::string address;        // sequence of (index,degree) pairs
    bool primary;
};
struct Result {
    std::string y, bt, compact_bt;
    std::string columns, atoms; // decimal, even for very large repeated prefixes
    std::size_t length = 0;
    std::size_t record_count = 0;
    std::vector<RecordLink> records; // optional diagram data for manageable words
    bool by_chain = false;           // long pure-ended chain, verified by §16
    bool compressed = false;         // materializing the whole BT value would exceed the display limit
};
// Throws std::invalid_argument on malformed/nonstandard input. Every successful
// conversion has been re-read by the algorithm for the other direction.
Result convert(Direction direction, std::string_view input);
std::string json(Direction direction, std::string_view input, bool compact = false) noexcept;
// Public rows start at zero. An ordinal lists nonzero (exponent, coefficient)
// pairs in descending order. Cell and left-row indices address rows[].
// The right leg of every non-bottom cell ends at its column predecessor.
using MountainRow = std::vector<std::pair<int, int>>;
struct MountainCell {
    std::string value;
    int row, left_column, left_row;
};
struct Mountain {
    std::vector<MountainRow> rows;
    std::vector<std::vector<MountainCell>> columns;
    std::size_t original_columns = 0;
    bool more_rows = false;
};
// This draws the actual input, even when it fails the conversion's return test.
Mountain mountain(std::string_view y);
std::string mountain_json(std::string_view y) noexcept;
} // namespace btbms
