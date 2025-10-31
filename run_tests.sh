#!/usr/bin/env bash
# EmailGen Test Runner Script
# Run all tests with various configurations

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test configuration
PYTEST_ARGS=""
TEST_TYPE="${1:-all}"
VERBOSE="${VERBOSE:-false}"

# Print header
echo -e "${GREEN}╔════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║    EmailGen Test Suite Runner          ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════╝${NC}"
echo ""

# Function to print section headers
print_section() {
    echo -e "\n${YELLOW}▶ $1${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
}

# Function to check prerequisites
check_prerequisites() {
    print_section "Checking Prerequisites"

    # Check Python
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}✗ Python 3 not found${NC}"
        exit 1
    else
        echo -e "${GREEN}✓ Python 3 found: $(python3 --version)${NC}"
    fi

    # Check Docker
    if ! command -v docker &> /dev/null; then
        echo -e "${YELLOW}⚠ Docker not found - some tests will be skipped${NC}"
        PYTEST_ARGS="$PYTEST_ARGS -m 'not docker'"
    else
        echo -e "${GREEN}✓ Docker found: $(docker --version)${NC}"
    fi

    # Check pytest
    if ! python3 -c "import pytest" 2>/dev/null; then
        echo -e "${YELLOW}⚠ pytest not installed - installing test requirements...${NC}"
        pip3 install -q -r requirements-test.txt
    else
        echo -e "${GREEN}✓ pytest installed${NC}"
    fi
}

# Function to run unit tests
run_unit_tests() {
    print_section "Running Unit Tests"

    if [ "$VERBOSE" = "true" ]; then
        python3 -m pytest tests/unit/ -v --tb=short $PYTEST_ARGS
    else
        python3 -m pytest tests/unit/ --tb=short $PYTEST_ARGS
    fi
}

# Function to run infrastructure tests
run_infrastructure_tests() {
    print_section "Running Infrastructure Tests"

    if [ "$VERBOSE" = "true" ]; then
        python3 -m pytest tests/test_infrastructure.py -v --tb=short $PYTEST_ARGS
    else
        python3 -m pytest tests/test_infrastructure.py --tb=short $PYTEST_ARGS
    fi
}

# Function to run schema validation tests
run_schema_tests() {
    print_section "Running Schema Validation Tests"

    if [ "$VERBOSE" = "true" ]; then
        python3 -m pytest tests/test_schema_validation.py -v --tb=short $PYTEST_ARGS
    else
        python3 -m pytest tests/test_schema_validation.py --tb=short $PYTEST_ARGS
    fi
}

# Function to run integration tests
run_integration_tests() {
    print_section "Running Integration Tests"

    echo -e "${YELLOW}Note: Integration tests require Docker and may take several minutes${NC}"

    if [ "$VERBOSE" = "true" ]; then
        python3 -m pytest tests/integration/ -v --tb=short -m integration $PYTEST_ARGS
    else
        python3 -m pytest tests/integration/ --tb=short -m integration $PYTEST_ARGS
    fi
}

# Function to run quick tests (no Docker, no slow tests)
run_quick_tests() {
    print_section "Running Quick Tests (No Docker/Slow Tests)"

    PYTEST_ARGS="$PYTEST_ARGS -m 'not docker and not slow'"

    if [ "$VERBOSE" = "true" ]; then
        python3 -m pytest tests/ -v --tb=short $PYTEST_ARGS
    else
        python3 -m pytest tests/ --tb=short $PYTEST_ARGS
    fi
}

# Function to run tests for specific provider
run_provider_tests() {
    local provider=$1
    print_section "Running Tests for Provider: $provider"

    if [ "$VERBOSE" = "true" ]; then
        python3 -m pytest tests/ -v --tb=short -k "$provider" $PYTEST_ARGS
    else
        python3 -m pytest tests/ --tb=short -k "$provider" $PYTEST_ARGS
    fi
}

# Function to generate coverage report
generate_coverage() {
    print_section "Generating Coverage Report"

    python3 -m pytest tests/ \
        --cov=providers \
        --cov-report=html \
        --cov-report=term \
        --tb=short \
        $PYTEST_ARGS

    echo -e "${GREEN}Coverage report generated in htmlcov/index.html${NC}"
}

# Function to run all tests
run_all_tests() {
    run_infrastructure_tests
    run_schema_tests
    run_unit_tests

    if command -v docker &> /dev/null; then
        run_integration_tests
    else
        echo -e "${YELLOW}Skipping integration tests (Docker not available)${NC}"
    fi
}

# Main execution
check_prerequisites

case "$TEST_TYPE" in
    all)
        run_all_tests
        ;;
    unit)
        run_unit_tests
        ;;
    infrastructure|infra)
        run_infrastructure_tests
        ;;
    schema)
        run_schema_tests
        ;;
    integration|int)
        run_integration_tests
        ;;
    quick)
        run_quick_tests
        ;;
    coverage|cov)
        generate_coverage
        ;;
    protonmail|tmail|guerrillamail|mailinator|atomicmail)
        run_provider_tests "$TEST_TYPE"
        ;;
    *)
        echo -e "${RED}Unknown test type: $TEST_TYPE${NC}"
        echo ""
        echo "Usage: $0 [test_type]"
        echo ""
        echo "Available test types:"
        echo "  all           - Run all tests (default)"
        echo "  unit          - Run unit tests only"
        echo "  infrastructure- Run infrastructure tests"
        echo "  schema        - Run schema validation tests"
        echo "  integration   - Run integration tests"
        echo "  quick         - Run quick tests (no Docker/slow)"
        echo "  coverage      - Generate coverage report"
        echo "  <provider>    - Run tests for specific provider"
        echo ""
        echo "Environment variables:"
        echo "  VERBOSE=true  - Enable verbose output"
        echo ""
        echo "Examples:"
        echo "  $0              # Run all tests"
        echo "  $0 unit         # Run unit tests only"
        echo "  $0 quick        # Run quick tests"
        echo "  $0 protonmail   # Run ProtonMail tests"
        echo "  VERBOSE=true $0 # Run with verbose output"
        exit 1
        ;;
esac

# Print summary
echo ""
print_section "Test Summary"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed successfully!${NC}"
else
    echo -e "${RED}✗ Some tests failed. Check output above.${NC}"
    exit 1
fi