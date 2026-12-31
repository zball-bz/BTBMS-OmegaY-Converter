cmake_minimum_required(VERSION 3.20)
project(WeakOmegaY VERSION 1.0 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Use only the Boost headers. In particular, never put the host system's
# /usr/include ahead of the Emscripten sysroot.
find_path(BOOST_INCLUDE_DIR boost/multiprecision/cpp_int.hpp
          HINTS ENV BOOST_INCLUDEDIR ENV BOOST_ROOT
          PATHS /usr/include /usr/local/include /opt/homebrew/include
          PATH_SUFFIXES include
          NO_CMAKE_FIND_ROOT_PATH REQUIRED)
add_library(ordinal STATIC
  cpp/src/native.cpp cpp/src/mountain.cpp cpp/src/tiers.cpp cpp/src/bands.cpp cpp/src/chain.cpp
  cpp/src/arithmetic.cpp cpp/src/letters.cpp cpp/src/zones.cpp
  cpp/src/physical.cpp cpp/src/bt_packets.cpp cpp/src/read_y.cpp
  cpp/src/write_y.cpp cpp/src/convert.cpp cpp/src/api.cpp)
target_include_directories(ordinal PUBLIC cpp/include PRIVATE cpp/src)
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
  target_compile_options(ordinal PRIVATE -Wall -Wextra -Wpedantic)
endif()

if(EMSCRIPTEN)
  set(boost_headers "${CMAKE_CURRENT_BINARY_DIR}/headers")
  file(MAKE_DIRECTORY "${boost_headers}")
  if(NOT EXISTS "${boost_headers}/boost")
    file(CREATE_LINK "${BOOST_INCLUDE_DIR}/boost" "${boost_headers}/boost" SYMBOLIC)
  endif()
  target_include_directories(ordinal SYSTEM PRIVATE "${boost_headers}")
  # Boost embeds __FILE__ in arithmetic exceptions. Keep the published
  # WASM independent of its checkout path, including the include symlink.
  target_compile_options(ordinal PRIVATE "-ffile-prefix-map=${boost_headers}=headers")
  target_compile_options(ordinal PUBLIC -fexceptions)
  target_link_options(ordinal INTERFACE
    --no-entry -fexceptions -sMODULARIZE=1 -sEXPORT_NAME=createOrdinal
    -sEXPORTED_RUNTIME_METHODS=ccall -sALLOW_MEMORY_GROWTH=1
    -sINITIAL_MEMORY=33554432 -sSTACK_SIZE=8388608 -sMAXIMUM_MEMORY=536870912
    -sFILESYSTEM=0 -sDYNAMIC_EXECUTION=0)
  add_executable(engine cpp/src/wasm.cpp)
  target_link_libraries(engine PRIVATE ordinal)
  set_target_properties(engine PROPERTIES SUFFIX ".mjs")
  target_link_options(engine PRIVATE -sEXPORT_ES6=1 -sENVIRONMENT=web,worker,node)

  # file:// cannot reliably launch an ES module worker. Bundle the same
  # core in a classic blob worker, with its own embedded WebAssembly.
  add_executable(engine_offline cpp/src/wasm.cpp)
  target_link_libraries(engine_offline PRIVATE ordinal)
  set_target_properties(engine_offline PROPERTIES SUFFIX ".js")
  target_link_options(engine_offline PRIVATE
    -sENVIRONMENT=worker -sSINGLE_FILE=1 -sSINGLE_FILE_BINARY_ENCODE=0)
else()
  target_include_directories(ordinal SYSTEM PRIVATE "${BOOST_INCLUDE_DIR}")
  add_executable(btbms cpp/src/main.cpp)
  target_link_libraries(btbms PRIVATE ordinal)
  include(CTest)
  if(BUILD_TESTING)
    add_executable(ordinal_catalogue cpp/tests/catalogue.cpp)
    target_link_libraries(ordinal_catalogue PRIVATE ordinal)
    add_executable(ordinal_unit cpp/tests/unit.cpp)
    target_link_libraries(ordinal_unit PRIVATE ordinal)
    add_test(NAME converter COMMAND ordinal_unit)
  endif()
endif()
