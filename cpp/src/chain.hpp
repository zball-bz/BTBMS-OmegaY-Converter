#pragma once
#include "tiers.hpp"

namespace btbms::detail {
Tiers parseBranches(std::string_view text);
// Return a result only for long positive chains recognized on BOTH sides.
// All other shapes continue through the general native converters.
bool chainShortcut(Y& y, Tiers& b, bool fromBT);
V<Y> rowWeights(int size, const N& d);
} // namespace btbms::detail
