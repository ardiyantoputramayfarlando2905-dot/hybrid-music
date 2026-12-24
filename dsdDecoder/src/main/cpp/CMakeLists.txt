cmake_minimum_required(VERSION 3.22.1)
project(hybrid_dsd LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_library(log-lib log)

# BitChord DSD decimator (GPL-3.0 project source).
add_library(hybrid_dsd SHARED dsd_decimator.cpp)
target_compile_options(hybrid_dsd PRIVATE -O3 -fvisibility=hidden)
target_link_options(hybrid_dsd PRIVATE "-Wl,-z,max-page-size=16384")
target_link_libraries(hybrid_dsd PRIVATE ${log-lib})

# DST decoder remains a separate LGPL-2.1-or-later library.
add_library(hybrid_dst SHARED dst/decoder.c dst/jni.cpp)
target_include_directories(hybrid_dst PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/dst")
target_compile_options(hybrid_dst PRIVATE -O2 -Wall -Wextra -fvisibility=hidden)
target_link_options(hybrid_dst PRIVATE "-Wl,-z,max-page-size=16384")
target_link_libraries(hybrid_dst PRIVATE ${log-lib})
