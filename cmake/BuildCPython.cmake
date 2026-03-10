# BuildCPython.cmake
#
# Builds CPython from source (deps/cpython submodule) as a static library.
# Exports variables compatible with find_package(Python3) so downstream
# targets (python-dap, python-cellframe, plugin) can use them transparently.
#
# Exported variables:
#   Python3_INCLUDE_DIRS  — path to Python.h
#   Python3_LIBRARIES     — static libpython3.x.a + system deps
#   Python3_SOABI         — stable ABI tag (e.g. cpython-312-x86_64-linux-gnu)
#   CPYTHON_STDLIB_DIR    — path to Lib/ (Python standard library)
#   CPYTHON_INSTALL_DIR   — prefix where CPython is installed

include(ExternalProject)

set(CPYTHON_SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/deps/cpython")
set(CPYTHON_INSTALL_DIR "${CMAKE_CURRENT_BINARY_DIR}/cpython-install")
set(CPYTHON_VERSION_MAJOR 3)
set(CPYTHON_VERSION_MINOR 12)
set(CPYTHON_VERSION "${CPYTHON_VERSION_MAJOR}.${CPYTHON_VERSION_MINOR}")

if(NOT EXISTS "${CPYTHON_SOURCE_DIR}/configure")
    message(FATAL_ERROR
        "CPython source not found at ${CPYTHON_SOURCE_DIR}\n"
        "Run: git submodule update --init deps/cpython")
endif()

# Determine host triplet for cross-compilation support
if(CMAKE_CROSSCOMPILING)
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
        set(CPYTHON_HOST_TRIPLE "aarch64-linux-gnu")
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64|amd64")
        set(CPYTHON_HOST_TRIPLE "x86_64-linux-gnu")
    elseif(CMAKE_SYSTEM_NAME STREQUAL "Windows")
        set(CPYTHON_HOST_TRIPLE "x86_64-w64-mingw32")
    else()
        set(CPYTHON_HOST_TRIPLE "${CMAKE_SYSTEM_PROCESSOR}-linux-gnu")
    endif()

    # Cross-compile requires a native Python of the same version for _freeze_module
    if(NOT CPYTHON_BUILD_PYTHON)
        message(FATAL_ERROR
            "Cross-compiling CPython requires CPYTHON_BUILD_PYTHON to be set\n"
            "Point it to a native python3.${CPYTHON_VERSION_MINOR} binary")
    endif()

    set(CPYTHON_CROSS_ARGS
        "--host=${CPYTHON_HOST_TRIPLE}"
        "--build=x86_64-linux-gnu"
        "--with-build-python=${CPYTHON_BUILD_PYTHON}"
    )
    if(CMAKE_C_COMPILER)
        list(APPEND CPYTHON_CROSS_ARGS "CC=${CMAKE_C_COMPILER}")
    endif()
else()
    set(CPYTHON_CROSS_ARGS "")
endif()

# Configure flags for a minimal static build
set(CPYTHON_CONFIGURE_ARGS
    "--prefix=${CPYTHON_INSTALL_DIR}"
    "--disable-shared"
    "--disable-test-modules"
    "--without-doc-strings"
    "--with-ensurepip=no"
    "CFLAGS=-fPIC"
    ${CPYTHON_CROSS_ARGS}
)

# Use all cores for building
include(ProcessorCount)
ProcessorCount(NCPUS)
if(NOT NCPUS OR NCPUS EQUAL 0)
    set(NCPUS 4)
endif()

ExternalProject_Add(cpython_build
    SOURCE_DIR "${CPYTHON_SOURCE_DIR}"
    CONFIGURE_COMMAND
        "${CPYTHON_SOURCE_DIR}/configure" ${CPYTHON_CONFIGURE_ARGS}
    BUILD_COMMAND
        make -j${NCPUS}
    INSTALL_COMMAND
        make install
    BUILD_IN_SOURCE OFF
    BUILD_BYPRODUCTS
        "${CPYTHON_INSTALL_DIR}/lib/libpython${CPYTHON_VERSION}.a"
        "${CPYTHON_INSTALL_DIR}/include/python${CPYTHON_VERSION}/Python.h"
    LOG_CONFIGURE ON
    LOG_BUILD ON
    LOG_INSTALL ON
)

# Create an imported target for static libpython
add_library(cpython::libpython STATIC IMPORTED GLOBAL)
set_target_properties(cpython::libpython PROPERTIES
    IMPORTED_LOCATION "${CPYTHON_INSTALL_DIR}/lib/libpython${CPYTHON_VERSION}.a"
)
add_dependencies(cpython::libpython cpython_build)

# System libraries required by static libpython
set(CPYTHON_SYSTEM_DEPS "")
if(UNIX AND NOT APPLE)
    set(CPYTHON_SYSTEM_DEPS z m dl pthread util crypt)
elseif(APPLE)
    set(CPYTHON_SYSTEM_DEPS z m dl pthread)
elseif(WIN32)
    set(CPYTHON_SYSTEM_DEPS ws2_32 version shlwapi)
endif()

# Export variables compatible with find_package(Python3)
set(Python3_INCLUDE_DIRS "${CPYTHON_INSTALL_DIR}/include/python${CPYTHON_VERSION}" CACHE PATH "" FORCE)
set(Python3_LIBRARIES cpython::libpython ${CPYTHON_SYSTEM_DEPS} CACHE STRING "" FORCE)

# SOABI for extension modules
if(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64|amd64")
    set(_soabi_arch "x86_64-linux-gnu")
elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
    set(_soabi_arch "aarch64-linux-gnu")
else()
    set(_soabi_arch "${CMAKE_SYSTEM_PROCESSOR}-linux-gnu")
endif()
set(Python3_SOABI "cpython-${CPYTHON_VERSION_MAJOR}${CPYTHON_VERSION_MINOR}-${_soabi_arch}" CACHE STRING "" FORCE)

# Stdlib path (from source tree — no need to wait for install)
set(CPYTHON_STDLIB_DIR "${CPYTHON_SOURCE_DIR}/Lib" CACHE PATH "" FORCE)

message(STATUS "CPython ${CPYTHON_VERSION} static build configured:")
message(STATUS "  Source:     ${CPYTHON_SOURCE_DIR}")
message(STATUS "  Install:    ${CPYTHON_INSTALL_DIR}")
message(STATUS "  Include:    ${Python3_INCLUDE_DIRS}")
message(STATUS "  Library:    ${CPYTHON_INSTALL_DIR}/lib/libpython${CPYTHON_VERSION}.a")
message(STATUS "  SOABI:      ${Python3_SOABI}")
message(STATUS "  Stdlib:     ${CPYTHON_STDLIB_DIR}")
