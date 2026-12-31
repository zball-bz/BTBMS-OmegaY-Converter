#pragma once
#include "native.hpp"
namespace btbms::detail {
BT predict(const Y& y);
Y invert(const BT& t);
BT predictHead(const Y& h);
Y invertHead(const BT& t);
} // namespace btbms::detail
