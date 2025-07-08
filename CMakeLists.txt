cmake_minimum_required(VERSION 3.10)
project(cellframe-node-plugin-python C)

set(CMAKE_C_STANDARD 11)

# Plugin-specific configuration
option(SUPPORT_PYTHON_PLUGINS "Enable Python plugins support" ON)
option(BUILD_WITH_PYTHON_ENV "Build with bundled Python environment" ON)

# Find Python
if (BUILD_WITH_PYTHON_ENV)
    set(PYTHON_URL "https://pub.cellframe.net/3rdparty/python/cpython310.tar.xz")
    
    if (CPACK_DEBIAN_PACKAGE_ARCHITECTURE MATCHES "arm")
        set(PYTHON_URL "https://pub.cellframe.net/3rdparty/python/python-3.11.11-jammy-aarch64.tar.xz")
    endif()
    
    if (DARWIN)
        if (CMAKE_SYSTEM_PROCESSOR MATCHES "arm")
            set(PYTHON_URL "https://pub.cellframe.net/3rdparty/python/cpython-3.10.16+20250212-aarch64-apple-darwin-install_only.tar.gz")
        else ()
            set(PYTHON_URL "https://pub.cellframe.net/3rdparty/python/cpython-3.10.16%2B20250205-x86_64-apple-darwin-install_only.tar.gz")
        endif()
    endif()
    
    message("[+] Python Plugin: Build with python environment")
    message("    Downloading static prebuild cpython ${PYTHON_URL}")
    
    if(${CMAKE_VERSION} VERSION_GREATER_EQUAL "3.24")
        cmake_policy(SET CMP0135 NEW)
    endif()
    
    FetchContent_Declare(
        CPythonStatic
        URL ${PYTHON_URL}
    )
    FetchContent_MakeAvailable(CPythonStatic)
    
    list(APPEND CMAKE_PREFIX_PATH ${cpythonstatic_SOURCE_DIR})
    
    if (CPACK_DEBIAN_PACKAGE_ARCHITECTURE MATCHES "arm")
        find_package(Python EXACT 3.11 COMPONENTS Development REQUIRED)
    else()
        find_package(Python EXACT 3.10 COMPONENTS Development REQUIRED)
    endif()
    
    add_definitions("-DDAP_BUILD_WITH_PYTHON_ENV")
else()
    if(${CMAKE_VERSION} VERSION_GREATER_EQUAL "3.15")
        cmake_policy(SET CMP0094 NEW)
    endif()
    find_package(Python 3.8 COMPONENTS Interpreter Development REQUIRED)
    
    if(MACOS OR IOS)
        list(APPEND Python_LIBRARIES ssl crypto z util expat)
    elseif(LINUX OR BSD)
        if (CPACK_DEBIAN_PACKAGE_ARCHITECTURE MATCHES "arm")
            list(APPEND Python_LIBRARIES crypt nsl z util expat)
        else()
            list(APPEND Python_LIBRARIES ssl crypto crypt nsl z util expat)
        endif()
    endif()
endif()

# Add Python version definition
add_definitions("-DPYTHON_VERSION=\"python${Python_VERSION_MAJOR}.${Python_VERSION_MINOR}\"")

message("[*] Python Plugin version: ${Python_VERSION}")
message("[*] Python Plugin path: ${Python_EXECUTABLE}")
message("[*] Python Plugin includes: ${Python_INCLUDE_DIRS}")
message("[*] Python Plugin libraries: ${Python_LIBRARIES}")

# Include Python headers
include_directories(${Python_INCLUDE_DIRS})

# Add python-cellframe subdirectory
add_subdirectory(python-cellframe)

# Create the plugin library
add_library(${PROJECT_NAME} SHARED
    src/plugin_main.c
    src/plugin_python_init.c
)

# Link libraries
target_link_libraries(${PROJECT_NAME} 
    dap_plugins_python
    cellframe-sdk
    ${Python_LIBRARIES}
)

# Install the plugin
install(TARGETS ${PROJECT_NAME} DESTINATION lib/cellframe-node/plugins)

# Install Python environment if bundled
if (BUILD_WITH_PYTHON_ENV)
    if (DARWIN)
        set(PYTHON_PIP "${cpythonstatic_SOURCE_DIR}/bin/pip3")
        set(PYTHON_BIN "${cpythonstatic_SOURCE_DIR}/bin/python3.10")
        set(PYTHON_LIB "${cpythonstatic_SOURCE_DIR}/lib/libpython3.10.dylib")
        set(PYTHON_LIB_DIR "${cpythonstatic_SOURCE_DIR}/lib/python3.10")
        set(PYTHON_LIB_DIR_PRFX "python3.10")
        
        install(FILES ${PYTHON_PIP} DESTINATION lib/cellframe-node/plugins/python/bin/)
        install(FILES ${PYTHON_BIN} DESTINATION lib/cellframe-node/plugins/python/bin/)
        install(FILES ${PYTHON_LIB} DESTINATION lib/cellframe-node/plugins/python/lib/)
        install(DIRECTORY ${PYTHON_LIB_DIR} DESTINATION lib/cellframe-node/plugins/python/lib/ USE_SOURCE_PERMISSIONS)
    else()
        set(PYTHON_PIP "${cpythonstatic_SOURCE_DIR}/bin/pip3")
        set(PYTHON_BIN "${cpythonstatic_SOURCE_DIR}/bin/python3.10")
        set(PYTHON_LIB "${cpythonstatic_SOURCE_DIR}/lib/libpython3.10.so.1.0")
        set(PYTHON_LIB_DIR "${cpythonstatic_SOURCE_DIR}/lib/python3.10")
        set(PYTHON_LIB_DIR_PRFX "python3.10")
        
        if (CPACK_DEBIAN_PACKAGE_ARCHITECTURE MATCHES "arm")
            set(PYTHON_BIN "${cpythonstatic_SOURCE_DIR}/bin/python3.11")
            set(PYTHON_LIB "${cpythonstatic_SOURCE_DIR}/lib/libpython3.11.so.1.0")
            set(PYTHON_LIB_DIR "${cpythonstatic_SOURCE_DIR}/lib/python3.11")
            set(PYTHON_LIB_DIR_PRFX "python3.11")
        endif()
        
        install(FILES ${PYTHON_PIP} DESTINATION lib/cellframe-node/plugins/python/bin/)
        install(FILES ${PYTHON_BIN} DESTINATION lib/cellframe-node/plugins/python/bin/)
        install(FILES ${PYTHON_LIB} DESTINATION lib/cellframe-node/plugins/python/lib/)
        install(DIRECTORY ${PYTHON_LIB_DIR} DESTINATION lib/cellframe-node/plugins/python/lib/ USE_SOURCE_PERMISSIONS)
    endif()
    
    # Install Python modules
    install(DIRECTORY python-cellframe/dists/python-modules/pycfhelpers DESTINATION lib/cellframe-node/plugins/python/lib/${PYTHON_LIB_DIR_PRFX}/site-packages USE_SOURCE_PERMISSIONS)
    install(DIRECTORY python-cellframe/dists/python-modules/pycftools DESTINATION lib/cellframe-node/plugins/python/lib/${PYTHON_LIB_DIR_PRFX}/site-packages USE_SOURCE_PERMISSIONS)
    install(DIRECTORY python-cellframe/dists/interfaces DESTINATION lib/cellframe-node/plugins/python/lib/ USE_SOURCE_PERMISSIONS)
endif() 