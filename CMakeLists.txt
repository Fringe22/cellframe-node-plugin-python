cmake_minimum_required(VERSION 3.10)
project(cellframe-node-plugin-python C)

set(CMAKE_C_STANDARD 11)

# =========================================
# PLUGIN-PYTHON UNIVERSAL BUILD SYSTEM
# =========================================
# Plugin-python по умолчанию: SHARED (динамическая библиотека)
# НЕ линкует DAP SDK / Cellframe SDK напрямую
# Вшивает статически python-dap и python-cellframe из субмодулей

# Build configuration
option(BUILD_SHARED "Build plugin as shared library (default)" ON)
option(BUILD_PLUGIN_PACKAGE "Build binary plugin package" ON)
option(BUILD_STANDALONE_PACKAGE "Build standalone Python library package" ON)

if(BUILD_SHARED)
    message("[+] Plugin-Python: Building as SHARED library (default)")
    set(PLUGIN_LIB_TYPE SHARED)
    set(PLUGIN_BUILD_MODE "shared")
else()
    message("[+] Plugin-Python: Building as STATIC library")
    set(PLUGIN_LIB_TYPE STATIC)
    set(PLUGIN_BUILD_MODE "static")
endif()

# =========================================
# EMBEDDED STATIC DEPENDENCIES
# =========================================
# Force python-dap and python-cellframe to build as STATIC for embedding

# Build python-dap as static (embedded in plugin)
message("[+] Plugin-Python: Building python-dap as STATIC for embedding")
set(BUILD_SHARED OFF CACHE BOOL "Force python-dap to static" FORCE)
add_subdirectory(python-dap)

# Build python-cellframe as static (embedded in plugin) 
message("[+] Plugin-Python: Building python-cellframe as STATIC for embedding")
add_subdirectory(python-cellframe)

# Restore original BUILD_SHARED setting for plugin itself
if(PLUGIN_BUILD_MODE STREQUAL "shared")
    set(BUILD_SHARED ON CACHE BOOL "Restore original setting" FORCE)
else()
    set(BUILD_SHARED OFF CACHE BOOL "Restore original setting" FORCE)
endif()

# =========================================
# PLUGIN SOURCE FILES
# =========================================
set(PLUGIN_SOURCES
    src/plugin_main.c
    src/plugin_python_init.c
)

# =========================================
# PLUGIN TARGETS
# =========================================

# Package 1: Binary Plugin for CellFrame Node (default mode)
if(BUILD_PLUGIN_PACKAGE)
    add_library(cellframe-node-plugin-python ${PLUGIN_LIB_TYPE} ${PLUGIN_SOURCES})
    
    # Embed static python-dap and python-cellframe (NO SDK linking)
    target_link_libraries(cellframe-node-plugin-python PRIVATE python_dap python_cellframe)
    
    # Set plugin properties
    if(BUILD_SHARED)
        set_target_properties(cellframe-node-plugin-python PROPERTIES
            POSITION_INDEPENDENT_CODE ON
            VERSION 1.0.0
            SOVERSION 1
        )
        target_compile_definitions(cellframe-node-plugin-python PRIVATE PLUGIN_BUILDING_SHARED)
    else()
        target_compile_definitions(cellframe-node-plugin-python PRIVATE PLUGIN_BUILDING_STATIC)
    endif()
    
    message("[+] Plugin Target: cellframe-node-plugin-python (${PLUGIN_BUILD_MODE}, embeds static python-dap)")
    
    # Install plugin
    install(TARGETS cellframe-node-plugin-python
        LIBRARY DESTINATION lib/plugins
        ARCHIVE DESTINATION lib/plugins
        RUNTIME DESTINATION bin
    )
    
    # Install manifest
    install(FILES dist/plugin-python.json
        DESTINATION lib/plugins/manifests
    )
endif()

# Package 2: Standalone Python Library
if(BUILD_STANDALONE_PACKAGE)
    add_library(cellframe-standalone ${PLUGIN_LIB_TYPE} ${PLUGIN_SOURCES})
    
    # Embed static python-dap and python-cellframe
    target_link_libraries(cellframe-standalone PRIVATE python_dap python_cellframe)
    
    message("[+] Standalone Target: cellframe-standalone (${PLUGIN_BUILD_MODE})")
    
    # Install standalone library
    install(TARGETS cellframe-standalone
        LIBRARY DESTINATION lib/python/site-packages
        ARCHIVE DESTINATION lib/python/site-packages  
        RUNTIME DESTINATION bin
    )
endif()

# =========================================
# ARCHITECTURE SUMMARY
# =========================================
message("[+] ===========================================")
message("[+] PLUGIN-PYTHON BUILD ARCHITECTURE:")
message("[+] - Plugin mode: ${PLUGIN_BUILD_MODE}")
message("[+] - Python-dap: static (embedded, NO SDK)")
message("[+] - Python-cellframe: static (embedded, NO SDK)")
message("[+] - DAP SDK linking: NONE (embedded via python-dap)")
message("[+] - Cellframe SDK linking: NONE (embedded via python-cellframe)")
message("[+] ===========================================")

# CPack configuration
include(CPack)
