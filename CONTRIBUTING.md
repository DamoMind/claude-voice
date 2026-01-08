# Contributing to voice-claude

Thank you for your interest in contributing to voice-claude!

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR_USERNAME/voice-claude.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Install dependencies: `pip install -e ".[dev]"`

## Development Setup

### Prerequisites

- macOS 12.0+ (Monterey or later)
- Python 3.10+
- Node.js 18+ (for MCP server development)
- sox: `brew install sox`
- whisper.cpp: `brew install whisper-cpp`

### Install Development Dependencies

```bash
# Python dependencies
pip install -e ".[dev,macos-native]"

# MCP server dependencies
cd claude-code-plugin/mcp-server
npm install
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=voice_claude

# Run specific test file
pytest tests/test_config.py
```

### Code Style

We use the following tools for code quality:

- **black**: Code formatting
- **ruff**: Linting
- **mypy**: Type checking

```bash
# Format code
black voice_claude

# Check linting
ruff check voice_claude

# Type checking
mypy voice_claude
```

## Making Changes

### Python Code

1. Follow PEP 8 style guidelines
2. Add type hints to all functions
3. Include docstrings for public functions
4. Write tests for new functionality
5. Run `black` and `ruff` before committing

### MCP Server (Node.js)

1. Follow ES6+ conventions
2. Use JSDoc comments for functions
3. Test with Claude Code before submitting

## Pull Request Process

1. Update the README.md if needed
2. Add tests for new features
3. Ensure all tests pass
4. Update version in `__init__.py` and `pyproject.toml` if applicable
5. Submit a pull request with a clear description

### PR Title Format

- `feat: add new feature`
- `fix: resolve bug`
- `docs: update documentation`
- `refactor: improve code structure`
- `test: add tests`

## Reporting Issues

When reporting bugs, please include:

1. macOS version
2. Python version
3. Steps to reproduce
4. Expected vs actual behavior
5. Error messages or logs

## Feature Requests

For new features, please describe:

1. The problem you're trying to solve
2. Your proposed solution
3. Any alternatives considered

## License

By contributing, you agree that your contributions will be licensed under the Apache License 2.0.
