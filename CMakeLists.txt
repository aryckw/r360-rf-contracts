# r360-contracts C++ bindings and the cross-language contract tool.
#
# Building the generated sources is itself part of the gate: generation that does not
# compile is not a usable contract. The gRPC service stubs are compiled for the same
# reason, even though this repository owns no service implementation.
cmake_minimum_required(VERSION 3.22)
project(r360_contracts CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(Protobuf REQUIRED)
find_package(PkgConfig REQUIRED)
pkg_check_modules(GRPCPP REQUIRED grpc++)

file(GLOB_RECURSE R360_PB_SOURCES CONFIGURE_DEPENDS generated/cpp/*.pb.cc)
if(NOT R360_PB_SOURCES)
  message(FATAL_ERROR "no generated C++ sources; run 'make gen' first")
endif()

add_library(r360_contracts STATIC ${R360_PB_SOURCES})
target_include_directories(r360_contracts PUBLIC generated/cpp ${GRPCPP_INCLUDE_DIRS})
target_link_directories(r360_contracts PUBLIC ${GRPCPP_LIBRARY_DIRS})
target_link_libraries(r360_contracts PUBLIC ${Protobuf_LIBRARIES} ${GRPCPP_LIBRARIES})

add_executable(contract_tool cpp/src/contract_tool.cc)
# The tool resolves messages by name through the generated descriptor pool, so it holds
# no direct reference to any generated symbol. Without whole-archive linking the linker
# discards those objects, their static registrations never run, and every message type
# looks unknown at runtime.
target_link_libraries(contract_tool PRIVATE "$<LINK_LIBRARY:WHOLE_ARCHIVE,r360_contracts>")
target_compile_options(contract_tool PRIVATE -Wall -Wextra -Werror)
