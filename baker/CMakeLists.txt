cmake_minimum_required(VERSION 3.20)
project(gi_baker CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

find_package(embree 4 REQUIRED)
find_package(OpenImageDenoise 2 REQUIRED)
find_package(Threads REQUIRED)

add_executable(gi-baker
  src/main.cpp src/scene.cpp src/unwrap.cpp src/bake.cpp src/probes.cpp src/stb_impl.cpp
  third_party/xatlas.cpp)
target_include_directories(gi-baker PRIVATE src)
# Third-party single-file libraries: include as system headers so their warnings stay quiet.
target_include_directories(gi-baker SYSTEM PRIVATE third_party)
target_compile_options(gi-baker PRIVATE -Wall -Wextra -march=native)
set_source_files_properties(third_party/xatlas.cpp PROPERTIES COMPILE_OPTIONS "-w")
target_link_libraries(gi-baker PRIVATE embree OpenImageDenoise Threads::Threads)
