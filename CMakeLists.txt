cmake_minimum_required(VERSION 3.12)
project(cellframe-node-plugin-python C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_VERBOSE_MAKEFILE ON)
set(CMAKE_COLOR_MAKEFILE ON)

# =========================================
# BUILD OPTIONS
# =========================================
option(BUILD_PLUGIN_PACKAGE "Build binary plugin (.so) for cellframe-node" ON)
option(BUILD_WITH_NODE "Build cellframe-node with embedded SDK (for e2e testing)" OFF)
option(CELLFRAME_NO_OPTIMIZATION "Build without BMI/BMI2 CPU instructions" ON)

if(CELLFRAME_NO_OPTIMIZATION)
    set(DAP_CRYPTO_XKCP_PLAINC ON)
endif()

add_definitions(-DDAP_NET_CLIENT_NO_SSL)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

# =========================================
# PHASE 1: DAP SDK (root submodule)
# =========================================
# Build dap-sdk FIRST so downstream projects detect TARGET dap_sdk
message(STATUS "=========================================")
message(STATUS "Phase 1: DAP SDK (root)")
message(STATUS "=========================================")

include(dap-sdk/cmake/DapBuild.cmake)
include(dap-sdk/cmake/OS_Detection.cmake)
include(dap-sdk/cmake/PackageComponents.cmake)
include(dap-sdk/cmake/PackageDetection.cmake)

# Set DAP_TPL_DIR BEFORE dap-sdk so it picks up root's dap_tpl
set(DAP_TPL_DIR "${CMAKE_CURRENT_SOURCE_DIR}/tools/dap_tpl" CACHE PATH "Path to dap_tpl" FORCE)

set(_DAPSDK_MODULES "crypto plugin io network-core network-server network-client network-link_manager global-db")
if(BUILD_CELLFRAME_SDK_TESTS)
    set(_DAPSDK_MODULES "${_DAPSDK_MODULES} test-framework")
endif()
set(DAPSDK_MODULES "${_DAPSDK_MODULES}" CACHE STRING "DAP SDK modules" FORCE)
set(BUILD_SHARED ON CACHE BOOL "Build SDK as shared" FORCE)
if(BUILD_WITH_NODE)
    set(BUILD_STATIC ON CACHE BOOL "Build static SDK libs for node" FORCE)
endif()
set(INSTALL_DAP_SDK OFF CACHE BOOL "" FORCE)
set(INSTALL_SDK OFF CACHE BOOL "" FORCE)

add_subdirectory(dap-sdk)

message(STATUS "DAP SDK configured: target dap_sdk")

if(NOT EXISTS "${DAP_TPL_DIR}/dap_tpl.sh")
    message(WARNING "dap_tpl not found at ${DAP_TPL_DIR}")
else()
    message(STATUS "Using dap_tpl from root: ${DAP_TPL_DIR}")
endif()

# =========================================
# PHASE 2: CELLFRAME SDK (root submodule)
# =========================================
# cellframe-sdk detects TARGET dap_sdk (line 11/155) and reuses it
message(STATUS "=========================================")
message(STATUS "Phase 2: Cellframe SDK (root)")
message(STATUS "=========================================")

set(INSTALL_CELLFRAME_SDK OFF CACHE BOOL "" FORCE)

add_subdirectory(cellframe-sdk)

message(STATUS "Cellframe SDK configured: target cellframe_sdk")

# =========================================
# CPython static build from source
# =========================================
# Must come BEFORE python-dap/python-cellframe/plugin so that
# Python3_INCLUDE_DIRS, Python3_LIBRARIES, Python3_SOABI are set.
message(STATUS "=========================================")
message(STATUS "Building CPython from source (static)")
message(STATUS "=========================================")

include(cmake/BuildCPython.cmake)

# =========================================
# PHASE 3: PYTHON-DAP (root submodule)
# =========================================
# python-dap uses DAP_SDK_PATH + DAP_SDK_TARGET_NAME for external SDK
message(STATUS "=========================================")
message(STATUS "Phase 3: Python-DAP bindings (root)")
message(STATUS "=========================================")

set(DAP_SDK_PATH "${CMAKE_CURRENT_SOURCE_DIR}/dap-sdk" CACHE PATH "DAP SDK path" FORCE)
set(DAP_SDK_TARGET_NAME "dap_sdk" CACHE STRING "DAP SDK target" FORCE)
set(LINK_DAP_SDK_STATIC OFF CACHE BOOL "Dynamic linking" FORCE)

add_subdirectory(python-dap)

message(STATUS "Python-DAP configured: target python_dap")

# =========================================
# PHASE 4: PYTHON-CELLFRAME (root submodule)
# =========================================
# python-cellframe detects TARGET dap_sdk, cellframe_sdk, python_dap (Phase 1.2)
message(STATUS "=========================================")
message(STATUS "Phase 4: Python-Cellframe bindings (root)")
message(STATUS "=========================================")

add_subdirectory(python-cellframe)

message(STATUS "Python-Cellframe configured: target python_cellframe")

# =========================================
# PHASE 5: PLUGIN BINARY (.so for dlopen)
# =========================================
if(BUILD_PLUGIN_PACKAGE)
    message(STATUS "=========================================")
    message(STATUS "Phase 5: Plugin binary")
    message(STATUS "=========================================")

    set(PLUGIN_SOURCES
        src/plugin_main.c
        src/plugin_python_init.c
    )

    add_library(cellframe-node-plugin-python SHARED ${PLUGIN_SOURCES})
    add_dependencies(cellframe-node-plugin-python cpython_build)

    target_include_directories(cellframe-node-plugin-python PRIVATE
        ${CMAKE_CURRENT_SOURCE_DIR}/src
        ${Python3_INCLUDE_DIRS}
    )

    target_link_libraries(cellframe-node-plugin-python PRIVATE
        dap_sdk
        cellframe_sdk
        ${Python3_LIBRARIES}
    )

    # dap_plugin_binary expects: {name}.linux-common.{arch}.so (no lib prefix)
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64|amd64")
        set(DAP_ARCH "x86_64")
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
        set(DAP_ARCH "arm64")
    elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "armv7")
        set(DAP_ARCH "arm7")
    else()
        set(DAP_ARCH "${CMAKE_SYSTEM_PROCESSOR}")
    endif()

    if(LINUX)
        set(PLUGIN_FILENAME "plugin-python.linux-common.${DAP_ARCH}")
        set(PLUGIN_SUFFIX ".so")
    elseif(APPLE)
        set(PLUGIN_FILENAME "plugin-python.darwin.${DAP_ARCH}")
        set(PLUGIN_SUFFIX ".dylib")
    elseif(WIN32)
        set(PLUGIN_FILENAME "plugin-python.windows.${DAP_ARCH}")
        set(PLUGIN_SUFFIX ".dll")
    endif()

    set_target_properties(cellframe-node-plugin-python PROPERTIES
        POSITION_INDEPENDENT_CODE ON
        PREFIX ""
        OUTPUT_NAME "${PLUGIN_FILENAME}"
        SUFFIX "${PLUGIN_SUFFIX}"
    )

    set(PLUGIN_INSTALL_DIR "lib/plugins/plugin-python")
    set(PYTHON_MODULES_DIR "lib/python-modules")
    set(PYTHON_STDLIB_INSTALL_DIR "lib/python${CPYTHON_VERSION}")

    install(TARGETS cellframe-node-plugin-python
        LIBRARY DESTINATION ${PLUGIN_INSTALL_DIR} COMPONENT plugin
        RUNTIME DESTINATION ${PLUGIN_INSTALL_DIR} COMPONENT plugin
    )

    install(FILES dist/plugin-python.json
        DESTINATION ${PLUGIN_INSTALL_DIR}
        RENAME manifest.json
        COMPONENT plugin
    )

    install(FILES dist/plugin-python.cfg
        DESTINATION ${PLUGIN_INSTALL_DIR}
        COMPONENT plugin
    )

    # Python extension modules (loaded at runtime via import)
    if(TARGET python_dap)
        install(TARGETS python_dap
            LIBRARY DESTINATION ${PYTHON_MODULES_DIR} COMPONENT plugin
        )
    endif()
    if(TARGET python_cellframe)
        install(TARGETS python_cellframe
            LIBRARY DESTINATION ${PYTHON_MODULES_DIR} COMPONENT plugin
        )
    endif()

    # Bundled Python standard library (from CPython source)
    install(DIRECTORY "${CPYTHON_STDLIB_DIR}/"
        DESTINATION "${PYTHON_STDLIB_INSTALL_DIR}"
        COMPONENT plugin
        PATTERN "test" EXCLUDE
        PATTERN "tests" EXCLUDE
        PATTERN "idle_test" EXCLUDE
        PATTERN "tkinter" EXCLUDE
        PATTERN "turtledemo" EXCLUDE
        PATTERN "__pycache__" EXCLUDE
        PATTERN "*.pyc" EXCLUDE
    )

    target_compile_definitions(cellframe-node-plugin-python PRIVATE
        CPYTHON_STDLIB_REL_PATH="${PYTHON_STDLIB_INSTALL_DIR}"
        CPYTHON_INSTALL_PREFIX="${CMAKE_INSTALL_PREFIX}"
        CPYTHON_VERSION_STR="${CPYTHON_VERSION}"
    )

    message(STATUS "Plugin target: plugin-python (SHARED)")
    message(STATUS "  Bundled stdlib: ${PYTHON_STDLIB_INSTALL_DIR}")
endif()

# =========================================
# PHASE 6: CELLFRAME-NODE (optional, for e2e tests)
# =========================================
if(BUILD_WITH_NODE)
    message(STATUS "=========================================")
    message(STATUS "Phase 6: cellframe-node (embedded build)")
    message(STATUS "=========================================")

    set(CELLFRAME_NODE_EMBEDDED ON CACHE BOOL "Node built as subdirectory, SDKs provided externally" FORCE)
    set(SUPPORT_PYTHON_PLUGINS OFF CACHE BOOL "" FORCE)
    set(BUILD_WITH_PYTHON_ENV OFF CACHE BOOL "" FORCE)

    set(CELLFRAME_SDK_CMAKE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/cellframe-sdk/cmake" CACHE PATH "" FORCE)

    if(NOT TARGET cellframe-sdk)
        add_library(cellframe-sdk ALIAS cellframe_sdk)
    endif()

    add_subdirectory(cellframe-node)

    message(STATUS "cellframe-node configured (embedded, all SDK from root)")
endif()

# =========================================
# CPACK PACKAGING
# =========================================
set(CMAKE_INSTALL_PREFIX "/opt/cellframe-node" CACHE PATH "" FORCE)

set(CPACK_PACKAGE_NAME "cellframe-node-plugin-python")
set(CPACK_PACKAGE_VERSION "1.0.0")
set(CPACK_PACKAGE_DESCRIPTION_SUMMARY "Python plugins support for CellFrame Node")
set(CPACK_PACKAGE_VENDOR "Demlabs")
set(CPACK_PACKAGE_CONTACT "support@demlabs.net")
set(CPACK_PACKAGING_INSTALL_PREFIX "/opt/cellframe-node")

set(CPACK_GENERATOR "DEB")
set(CPACK_DEB_COMPONENT_INSTALL ON)
set(CPACK_COMPONENTS_ALL plugin)

set(CPACK_DEBIAN_PACKAGE_PRIORITY "optional")
set(CPACK_DEBIAN_PACKAGE_MAINTAINER "support@demlabs.net")
find_program(DPKG_CMD dpkg)
if(DPKG_CMD)
    execute_process(COMMAND "${DPKG_CMD}" --print-architecture
        OUTPUT_VARIABLE CPACK_DEBIAN_PACKAGE_ARCHITECTURE
        OUTPUT_STRIP_TRAILING_WHITESPACE)
else()
    set(CPACK_DEBIAN_PACKAGE_ARCHITECTURE "amd64")
endif()

if(DAP_PACKAGE_OS_SUFFIX)
    set(_pkg_suffix "${DAP_PACKAGE_OS_SUFFIX}")
else()
    set(_pkg_suffix "${CPACK_DEBIAN_PACKAGE_ARCHITECTURE}")
endif()

set(CPACK_DEBIAN_PLUGIN_PACKAGE_NAME "${CPACK_PACKAGE_NAME}")
set(CPACK_DEBIAN_PLUGIN_PACKAGE_DEPENDS "cellframe-node (>= 6.0)")
set(CPACK_DEBIAN_PLUGIN_PACKAGE_SECTION "python")
set(CPACK_DEBIAN_PLUGIN_FILE_NAME "${CPACK_PACKAGE_NAME}_${CPACK_PACKAGE_VERSION}_${_pkg_suffix}.deb")
set(CPACK_DEBIAN_PLUGIN_PACKAGE_CONTROL_EXTRA
    "${CMAKE_CURRENT_SOURCE_DIR}/os/debian/postinst"
    "${CMAKE_CURRENT_SOURCE_DIR}/os/debian/prerm"
)

include(CPack)

# =========================================
# BUILD SUMMARY
# =========================================
message(STATUS "=========================================")
message(STATUS "cellframe-node-plugin-python configuration:")
message(STATUS "  DAP SDK:          dap_sdk (SHARED, from root)")
message(STATUS "  Cellframe SDK:    cellframe_sdk (SHARED, from root)")
message(STATUS "  dap_tpl:          ${DAP_TPL_DIR}")
message(STATUS "  Python-DAP:       python_dap (external SDK)")
message(STATUS "  Python-Cellframe: python_cellframe (external SDK)")
if(BUILD_PLUGIN_PACKAGE)
    message(STATUS "  Plugin:           plugin-python.so")
endif()
if(BUILD_WITH_NODE)
    message(STATUS "  Node:             cellframe-node (embedded)")
endif()
message(STATUS "=========================================")
