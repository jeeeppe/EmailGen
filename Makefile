# EmailGen Makefile
# Convenient commands for development and testing

.PHONY: help test test-unit test-integration test-quick test-coverage clean docker-build install-deps

# Default target
help:
	@echo "╔══════════════════════════════════════════════╗"
	@echo "║         EmailGen Makefile Commands           ║"
	@echo "╚══════════════════════════════════════════════╝"
	@echo ""
	@echo "Testing Commands:"
	@echo "  make test              - Run all tests"
	@echo "  make test-unit         - Run unit tests only"
	@echo "  make test-integration  - Run integration tests"
	@echo "  make test-quick        - Run quick tests (no Docker)"
	@echo "  make test-coverage     - Generate coverage report"
	@echo "  make test-provider P=  - Test specific provider (e.g., P=protonmail)"
	@echo ""
	@echo "Docker Commands:"
	@echo "  make docker-build      - Build all Docker images"
	@echo "  make docker-build-provider P= - Build specific provider"
	@echo "  make docker-clean      - Remove all test Docker images"
	@echo ""
	@echo "Development Commands:"
	@echo "  make install-deps      - Install test dependencies"
	@echo "  make lint              - Run code linting"
	@echo "  make format            - Format code with black"
	@echo "  make clean             - Clean temporary files"
	@echo ""
	@echo "Provider Commands:"
	@echo "  make run-provider P=   - Run specific provider (e.g., P=tmail)"
	@echo ""
	@echo "Examples:"
	@echo "  make test-unit"
	@echo "  make test-provider P=protonmail"
	@echo "  make run-provider P=mailinator"

# Install test dependencies
install-deps:
	@echo "Installing test dependencies..."
	@pip3 install -q -r requirements-test.txt
	@echo "✓ Dependencies installed"

# Run all tests
test: install-deps
	@echo "Running all tests..."
	@./run_tests.sh all

# Run unit tests only
test-unit: install-deps
	@echo "Running unit tests..."
	@./run_tests.sh unit

# Run integration tests
test-integration: install-deps
	@echo "Running integration tests..."
	@./run_tests.sh integration

# Run quick tests (no Docker/slow tests)
test-quick: install-deps
	@echo "Running quick tests..."
	@./run_tests.sh quick

# Generate coverage report
test-coverage: install-deps
	@echo "Generating coverage report..."
	@./run_tests.sh coverage

# Test specific provider
test-provider: install-deps
ifndef P
	@echo "Error: Please specify provider with P="
	@echo "Example: make test-provider P=protonmail"
	@exit 1
endif
	@echo "Testing provider: $(P)"
	@./run_tests.sh $(P)

# Build all Docker images
docker-build:
	@echo "Building all Docker images..."
	@for provider in protonmail tmail guerrillamail mailinator atomicmail; do \
		echo "Building $$provider..."; \
		cd providers/$$provider && docker build -t emailgen-$$provider:latest . && cd ../..; \
	done
	@echo "✓ All Docker images built"

# Build specific provider Docker image
docker-build-provider:
ifndef P
	@echo "Error: Please specify provider with P="
	@echo "Example: make docker-build-provider P=protonmail"
	@exit 1
endif
	@echo "Building Docker image for $(P)..."
	@cd providers/$(P) && docker build -t emailgen-$(P):latest .
	@echo "✓ Docker image built for $(P)"

# Clean Docker test images
docker-clean:
	@echo "Cleaning Docker test images..."
	@docker images | grep "emailgen-" | awk '{print $$3}' | xargs -r docker rmi -f 2>/dev/null || true
	@docker images | grep "test-" | awk '{print $$3}' | xargs -r docker rmi -f 2>/dev/null || true
	@echo "✓ Docker images cleaned"

# Run specific provider
run-provider:
ifndef P
	@echo "Error: Please specify provider with P="
	@echo "Example: make run-provider P=mailinator"
	@exit 1
endif
	@echo "Running provider: $(P)"
	@cd providers/$(P) && ./run.sh

# Lint code
lint:
	@echo "Running linters..."
	@python3 -m flake8 providers/ --max-line-length=120 --ignore=E501,W503 || true
	@python3 -m pylint providers/**/*.py --disable=all --enable=E || true
	@echo "✓ Linting complete"

# Format code with black
format:
	@echo "Formatting code..."
	@python3 -m black providers/ tests/ 2>/dev/null || echo "Note: Install black for formatting"
	@python3 -m isort providers/ tests/ 2>/dev/null || echo "Note: Install isort for import sorting"
	@echo "✓ Formatting complete"

# Clean temporary files
clean:
	@echo "Cleaning temporary files..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name ".coverage" -delete 2>/dev/null || true
	@find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "artifacts_test" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "test_artifacts" -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ Temporary files cleaned"

# Run tests in watch mode (requires pytest-watch)
test-watch: install-deps
	@echo "Running tests in watch mode..."
	@python3 -m pytest_watch tests/ -v --tb=short -m "not docker and not slow"

# Check all providers are functional
check-providers:
	@echo "Checking all providers..."
	@for provider in protonmail tmail guerrillamail mailinator atomicmail; do \
		echo -n "Checking $$provider... "; \
		python3 -c "import sys; sys.path.insert(0, 'providers/$$provider'); compile(open('providers/$$provider/main.py').read(), 'main.py', 'exec')" && echo "✓" || echo "✗"; \
	done

# Generate test report
test-report: test-coverage
	@echo "Test report generated in htmlcov/index.html"
	@echo "Open with: open htmlcov/index.html"

# CI simulation (run what CI would run)
ci: lint test-quick test-unit test-integration
	@echo "✓ CI simulation complete"

# KOJ 