cmake_minimum_required(VERSION 3.10)
project(cellframe-node-plugin-python C)

set(CMAKE_C_STANDARD 11)

# Build configuration
option(BUILD_PLUGIN_PACKAGE "Build binary plugin package" ON)
option(BUILD_STANDALONE_PACKAGE "Build standalone Python library package" ON)

# Common source files
set(PLUGIN_SOURCES
    src/plugin_main.c
    src/plugin_python_init.c
)

# Package 1: Binary Plugin for CellFrame Node
if(BUILD_PLUGIN_PACKAGE)
    add_library(cellframe-node-plugin-python SHARED ${PLUGIN_SOURCES})
    
    # Install plugin
    install(TARGETS cellframe-node-plugin-python
        LIBRARY DESTINATION lib/plugins
        RUNTIME DESTINATION bin
    )
    
    # Install manifest
    install(FILES dist/plugin-python.json
        DESTINATION lib/plugins/manifests
    )
endif()

# Package 2: Standalone Python Library
if(BUILD_STANDALONE_PACKAGE)
    add_library(cellframe-standalone SHARED ${PLUGIN_SOURCES})
    
    # Install standalone library
    install(TARGETS cellframe-standalone
        LIBRARY DESTINATION lib/python/site-packages
        RUNTIME DESTINATION bin
    )
endif()

# CPack configuration
include(CPack)
