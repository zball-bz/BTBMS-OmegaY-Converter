#include "btbms.hpp"
#include <emscripten/emscripten.h>

// The module is owned by one web worker. ccall copies the UTF-8 result
// before the next request can overwrite this buffer.
extern "C" EMSCRIPTEN_KEEPALIVE const char* convert_ordinal(int from_bt, const char* input) {
    static std::string result;
    result = btbms::json(from_bt ? btbms::Direction::from_bt : btbms::Direction::from_y, input);
    return result.c_str();
}

extern "C" EMSCRIPTEN_KEEPALIVE const char* build_mountain(const char* input) {
    static std::string result;
    result = btbms::mountain_json(input);
    return result.c_str();
}
