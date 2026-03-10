#!/usr/bin/env bash
#
# Unified test runner for Cellframe Python Plugin
#
# Usage:
#   ./tests/run.sh                     # Run all tests
#   ./tests/run.sh --e2e               # Run only E2E tests
#   ./tests/run.sh --clean             # Clean cache before running
#   ./tests/run.sh --rebuild           # Rebuild Docker images
#   ./tests/run.sh --keep-running      # Don't stop network after tests
#   ./tests/run.sh --skip-build        # Skip building (use existing)
#   ./tests/run.sh --stop              # Stop stage environment
#

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[ OK ]${NC} $1"; }
error()   { echo -e "${RED}[ERR ]${NC} $1" >&2; }
warning() { echo -e "${YELLOW}[WARN]${NC} $1"; }

# Directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
STAGE_ENV_DIR="$PROJECT_ROOT/tools/stage-env"
STAGE_ENV_WRAPPER="$STAGE_ENV_DIR/stage-env"
STAGE_ENV_CONFIG="$SCRIPT_DIR/stage-env.cfg"

# Test directories
E2E_TESTS="$SCRIPT_DIR/e2e"
FIXTURES_DIR="$SCRIPT_DIR/fixtures"

# Build directories
BUILD_DIR="$PROJECT_ROOT/build"

# Parse arguments
RUN_E2E=false
CLEAN_BEFORE=false
KEEP_RUNNING=false
REBUILD_IMAGES=false
SKIP_BUILD=false
PKGS_UPDATE=false
STOP_ENV=false
SPECIFIC_TESTS=()

while [[ $# -gt 0 ]]; do
    case $1 in
        --e2e)
            RUN_E2E=true
            shift
            ;;
        --clean)
            CLEAN_BEFORE=true
            shift
            ;;
        --keep-running)
            KEEP_RUNNING=true
            shift
            ;;
        --rebuild)
            REBUILD_IMAGES=true
            shift
            ;;
        --skip-build)
            SKIP_BUILD=true
            shift
            ;;
        --pkgs-update)
            PKGS_UPDATE=true
            shift
            ;;
        --stop)
            STOP_ENV=true
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS] [TEST_PATH...]"
            echo ""
            echo "Options:"
            echo "  --e2e           Run only E2E tests"
            echo "  --clean         Clean cache before running"
            echo "  --keep-running  Don't stop the network after tests"
            echo "  --rebuild       Rebuild Docker images"
            echo "  --skip-build    Skip building (use existing artifacts)"
            echo "  --pkgs-update   Update packages in running containers"
            echo "  --stop          Stop stage environment"
            echo "  -h, --help      Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0                                    # Run all tests"
            echo "  $0 --e2e                              # Run all E2E tests"
            echo "  $0 --clean --e2e                      # Clean and run E2E"
            echo "  $0 --keep-running                     # Keep network after tests"
            echo "  $0 --stop                             # Stop stage environment"
            echo "  $0 tests/e2e/plugin_loading           # Run specific suite"
            echo ""
            exit 0
            ;;
        -*)
            error "Unknown option: $1"
            exit 1
            ;;
        *)
            SPECIFIC_TESTS+=("$1")
            shift
            ;;
    esac
done

# Handle --stop
if [ "$STOP_ENV" = true ]; then
    info "Stopping stage environment..."
    if [ -x "$STAGE_ENV_WRAPPER" ]; then
        pushd "$STAGE_ENV_DIR" > /dev/null
        STAGE_ENV_CONFIG_ABS="$(cd "$(dirname "$STAGE_ENV_CONFIG")" && pwd)/$(basename "$STAGE_ENV_CONFIG")"
        ./stage-env --config="$STAGE_ENV_CONFIG_ABS" stop || true
        popd > /dev/null
    else
        error "stage-env wrapper not found: $STAGE_ENV_WRAPPER"
        exit 1
    fi
    success "Stage environment stopped"
    exit 0
fi

# Handle --pkgs-update
if [ "$PKGS_UPDATE" = true ]; then
    info "Updating packages in running containers..."
    if [ -x "$STAGE_ENV_WRAPPER" ]; then
        pushd "$STAGE_ENV_DIR" > /dev/null
        STAGE_ENV_CONFIG_ABS="$(cd "$(dirname "$STAGE_ENV_CONFIG")" && pwd)/$(basename "$STAGE_ENV_CONFIG")"
        ./stage-env --config="$STAGE_ENV_CONFIG_ABS" pkgs-update || exit $?
        popd > /dev/null
    else
        error "stage-env wrapper not found: $STAGE_ENV_WRAPPER"
        exit 1
    fi
    success "Package update completed"
    exit 0
fi

# Default: run all
if [ ${#SPECIFIC_TESTS[@]} -eq 0 ] && ! $RUN_E2E; then
    RUN_E2E=true
fi

info "Cellframe Python Plugin — Test Runner"
echo "────────────────────────────────────────"

# Check prerequisites
info "Checking prerequisites..."

if ! command -v docker &> /dev/null; then
    error "Docker is required but not installed"
    exit 1
fi

if [ ! -x "$STAGE_ENV_WRAPPER" ]; then
    error "stage-env not found at $STAGE_ENV_WRAPPER"
    error "Ensure tools/stage-env submodule is initialized: git submodule update --init"
    exit 1
fi

success "Prerequisites OK"

# Build phase
NODE_DEB=""
PLUGIN_DEB=""

if $SKIP_BUILD; then
    info "Skipping build (--skip-build)"
    NODE_DEB=$(find "$BUILD_DIR" -maxdepth 1 -name "cellframe-node-*.deb" -not -name "cellframe-node-plugin-*" -type f 2>/dev/null | sort | tail -n 1)
    PLUGIN_DEB=$(find "$BUILD_DIR" -maxdepth 1 -name "cellframe-node-plugin-python_*.deb" -type f 2>/dev/null | sort | tail -n 1)
else
    info "Building cellframe-node + python plugin..."
    mkdir -p "$BUILD_DIR"
    cd "$BUILD_DIR"

    info "  CMake configure..."
    cmake "$PROJECT_ROOT" \
        -DBUILD_WITH_NODE=ON \
        -DBUILD_PLUGIN_PACKAGE=ON \
        -DCMAKE_BUILD_TYPE=Debug \
        || { error "CMake configure failed"; exit 1; }

    info "  Building targets..."
    make -j"$(nproc)" \
        cellframe-node cellframe-node-cli cellframe-node-tool \
        cellframe-node-plugin-python python_dap python_cellframe \
        || { error "Build failed"; exit 1; }

    info "  Creating DEB packages..."
    cpack -G DEB || warning "Plugin DEB packaging failed (non-fatal)"
    cpack -G DEB --config cellframe-node/CPackConfig.cmake || warning "Node DEB packaging failed (non-fatal)"

    NODE_DEB=$(find "$BUILD_DIR" -maxdepth 1 -name "cellframe-node-*.deb" -not -name "cellframe-node-plugin-*" -type f 2>/dev/null | sort | tail -n 1)
    PLUGIN_DEB=$(find "$BUILD_DIR" -maxdepth 1 -name "cellframe-node-plugin-python_*.deb" -type f 2>/dev/null | sort | tail -n 1)

    cd "$PROJECT_ROOT"
fi

if [ -n "$NODE_DEB" ]; then
    success "Node DEB: $(basename "$NODE_DEB")"
else
    warning "No node DEB found — stage-env will use configured node_source"
fi

if [ -n "$PLUGIN_DEB" ]; then
    success "Plugin DEB: $(basename "$PLUGIN_DEB")"
else
    warning "No plugin DEB found — plugin installation tests will be skipped"
fi

# Update stage-env.cfg with local paths (node DEB + plugin DEB)
if [ -f "$STAGE_ENV_CONFIG" ]; then
    info "Updating stage-env.cfg with build paths..."

    if [ -n "$NODE_DEB" ]; then
        # node_source local_path is relative to stage-env dir (tools/stage-env)
        NODE_DEB_REL=$(realpath --relative-to="$STAGE_ENV_DIR" "$NODE_DEB" 2>/dev/null || echo "$NODE_DEB")
        sed -i "s|^local_path = .*|local_path = $NODE_DEB_REL|" "$STAGE_ENV_CONFIG"
    fi

    if [ -n "$PLUGIN_DEB" ]; then
        # extra_packages paths are relative to project root
        PLUGIN_DEB_REL=$(realpath --relative-to="$PROJECT_ROOT" "$PLUGIN_DEB" 2>/dev/null || echo "$PLUGIN_DEB")
        sed -i "s|^local_plugin = .*|local_plugin = $PLUGIN_DEB_REL|" "$STAGE_ENV_CONFIG"
    fi

    success "stage-env.cfg updated"
fi

# Clean if requested
if $CLEAN_BEFORE; then
    warning "Cleaning test environment..."
    pushd "$STAGE_ENV_DIR" > /dev/null
    STAGE_ENV_CONFIG_ABS="$(cd "$(dirname "$STAGE_ENV_CONFIG")" && pwd)/$(basename "$STAGE_ENV_CONFIG")"
    ./stage-env --config="$STAGE_ENV_CONFIG_ABS" clean --all || true
    popd > /dev/null
    success "Environment cleaned"
fi

# Track results
TEST_EXIT=0

echo ""
info "═══════════════════════════════════"
info "Running Tests"
info "═══════════════════════════════════"
echo ""

# Start stage environment
pushd "$STAGE_ENV_DIR" > /dev/null
STAGE_ENV_CONFIG_ABS="$(cd "$(dirname "$STAGE_ENV_CONFIG")" && pwd)/$(basename "$STAGE_ENV_CONFIG")"

START_ARGS="--wait"
if $REBUILD_IMAGES; then
    START_ARGS="$START_ARGS --rebuild"
fi

info "Starting stage environment..."
./stage-env --config="$STAGE_ENV_CONFIG_ABS" start $START_ARGS || TEST_EXIT=$?
popd > /dev/null

if [ $TEST_EXIT -eq 0 ]; then
    success "Stage environment started"

    # Deploy test fixtures into all node containers
    if [ -d "$FIXTURES_DIR" ]; then
        info "Deploying test fixtures into containers..."
        CONTAINERS=$(sg docker -c "docker ps --filter 'label=com.docker.compose.project=cellframe-stage' --format '{{.Names}}'" 2>/dev/null || true)
        for container in $CONTAINERS; do
            if [[ "$container" == *"node"* ]]; then
                sg docker -c "docker exec $container mkdir -p /opt/cellframe-node/share/test-fixtures"
                sg docker -c "docker cp $FIXTURES_DIR/. $container:/opt/cellframe-node/share/test-fixtures/"
                success "  Fixtures deployed to $container"
            fi
        done
    fi

    # Collect test directories
    TEST_DIRS=()

    if [ ${#SPECIFIC_TESTS[@]} -gt 0 ]; then
        for test_path in "${SPECIFIC_TESTS[@]}"; do
            if [[ "$test_path" == /* ]]; then
                abs_path="$test_path"
            else
                abs_path="$PROJECT_ROOT/$test_path"
            fi
            rel_from_stage_env=$(realpath --relative-to="$STAGE_ENV_DIR" "$abs_path" 2>/dev/null || echo "$abs_path")
            if [ -e "$abs_path" ]; then
                TEST_DIRS+=("$rel_from_stage_env")
            else
                warning "Test path not found: $test_path"
            fi
        done
    else
        if $RUN_E2E && [ -d "$E2E_TESTS" ]; then
            rel_path=$(realpath --relative-to="$STAGE_ENV_DIR" "$E2E_TESTS")
            TEST_DIRS+=("$rel_path")
        fi
    fi

    # Run tests
    if [ ${#TEST_DIRS[@]} -gt 0 ]; then
        info "Running ${#TEST_DIRS[@]} test suite(s)..."

        pushd "$STAGE_ENV_DIR" > /dev/null
        ./stage-env --config="$STAGE_ENV_CONFIG_ABS" run-tests --no-start-network "${TEST_DIRS[@]}" || TEST_EXIT=$?
        popd > /dev/null
    else
        warning "No test directories found"
    fi

    # Stop environment
    if $KEEP_RUNNING; then
        warning "Keeping stage environment running (--keep-running)"
    else
        info "Stopping stage environment..."
        pushd "$STAGE_ENV_DIR" > /dev/null
        ./stage-env --config="$STAGE_ENV_CONFIG_ABS" stop || true
        popd > /dev/null
        success "Stage environment stopped"
    fi
else
    error "Failed to start stage environment"
fi

# Summary
echo ""
echo "════════════════════════════════════"
echo " Test Results Summary"
echo "════════════════════════════════════"

if [ $TEST_EXIT -eq 0 ]; then
    success "All tests: PASSED"
else
    error "Tests: FAILED (exit code: $TEST_EXIT)"
fi

echo "════════════════════════════════════"

exit $TEST_EXIT
