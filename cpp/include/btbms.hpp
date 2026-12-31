#pragma once
#include <cstddef>
#include <string>
#include <string_view>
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
} // namespace btbms
