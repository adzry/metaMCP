# Contributing to metaMCP

Thank you for your interest in contributing to metaMCP! This document provides guidelines and instructions for contributing.

## Getting Started

### 1. Fork and Clone

```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR-USERNAME/metamcp.git
cd metamcp
```

### 2. Set Up Development Environment

```bash
# Run setup
make setup

# Configure your API keys in .env
cp .env.example .env
nano .env

# Start services
make start
```

### 3. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

## Development Workflow

### Making Changes

1. **Write Code**: Make your changes in the appropriate service directory
2. **Test Locally**: Run tests to ensure nothing breaks
3. **Check Logs**: Verify your changes work as expected
4. **Document**: Update documentation if needed

### Testing Your Changes

```bash
# Run all tests
make test

# Start services with your changes
make restart

# Check health
make health

# View logs
make logs-f
```

### Code Style

#### Python Code
- Follow PEP 8
- Use type hints where possible
- Add docstrings to functions and classes
- Keep functions focused and single-purpose

```python
def example_function(param: str) -> dict:
    """
    Brief description of what this function does.
    
    Args:
        param: Description of the parameter
        
    Returns:
        Description of return value
    """
    # Implementation
    return {"result": param}
```

#### JavaScript/Node.js Code
- Use ES6+ features
- Use `const` and `let`, not `var`
- Add JSDoc comments for functions
- Use async/await for asynchronous operations

```javascript
/**
 * Brief description of what this function does.
 * @param {string} param - Description of the parameter
 * @returns {Promise<object>} Description of return value
 */
async function exampleFunction(param) {
    // Implementation
    return { result: param };
}
```

## Submitting Changes

### 1. Commit Your Changes

```bash
# Stage your changes
git add .

# Commit with a clear message
git commit -m "feat: add new feature X"
# or
git commit -m "fix: resolve issue with Y"
```

### Commit Message Format

Use conventional commits:

- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation changes
- `style:` - Code style changes (formatting, etc.)
- `refactor:` - Code refactoring
- `test:` - Adding or updating tests
- `chore:` - Maintenance tasks

Examples:
```
feat: add support for Gemini API
fix: resolve memory leak in backend
docs: update deployment guide
refactor: simplify authentication logic
test: add integration tests for MCP gateway
```

### 2. Push to Your Fork

```bash
git push origin feature/your-feature-name
```

### 3. Create Pull Request

1. Go to the original repository on GitHub
2. Click "New Pull Request"
3. Select your fork and branch
4. Fill in the PR template with:
   - Clear description of changes
   - Related issue numbers (if applicable)
   - Testing performed
   - Screenshots (if UI changes)

## Pull Request Guidelines

### PR Checklist

- [ ] Code follows project style guidelines
- [ ] Tests pass (`make test`)
- [ ] Documentation updated (if needed)
- [ ] Commit messages follow conventional format
- [ ] PR description is clear and complete
- [ ] Changes are focused (one feature/fix per PR)
- [ ] No merge conflicts

### Review Process

1. **Automated Checks**: GitHub Actions will run tests
2. **Code Review**: Maintainers will review your code
3. **Feedback**: Address any requested changes
4. **Approval**: Once approved, your PR will be merged

## Areas for Contribution

### High Priority

- [ ] Add support for more LLM providers (Google Gemini, Cohere, etc.)
- [ ] Implement vector database for semantic search
- [ ] Add real-time streaming responses
- [ ] Kubernetes deployment manifests
- [ ] Comprehensive test suite
- [ ] Performance optimizations
- [ ] Security enhancements

### Documentation

- [ ] API documentation
- [ ] Tutorial videos
- [ ] Use case examples
- [ ] Architecture diagrams
- [ ] Troubleshooting guides

### Infrastructure

- [ ] Monitoring dashboards
- [ ] Logging improvements
- [ ] Backup automation
- [ ] CI/CD pipeline enhancements

## Development Tips

### Running Individual Services

Instead of running all services, you can run one for development:

```bash
# Python backend
cd production-agent/backend
pip install -r requirements.txt
uvicorn main:app --reload

# Node service
cd fullstack-llm-app
npm install
npm start
```

### Debugging

```bash
# View logs for specific service
docker-compose logs -f production-backend

# Execute commands in container
docker exec -it production-backend /bin/bash

# Check environment variables
docker exec production-backend env
```

### Common Issues

#### Port Already in Use

```bash
# Find process using port
lsof -i :80

# Kill the process or change port in docker-compose.yml
```

#### Docker Build Fails

```bash
# Clear Docker cache
docker system prune -a

# Rebuild without cache
docker-compose build --no-cache
```

## Code of Conduct

### Our Standards

- Be respectful and inclusive
- Accept constructive criticism gracefully
- Focus on what's best for the community
- Show empathy towards others

### Unacceptable Behavior

- Harassment or discriminatory language
- Personal attacks or insults
- Publishing others' private information
- Other unprofessional conduct

## Getting Help

### Resources

- **Documentation**: Check README.md and docs/
- **Issues**: Search existing issues first
- **Discussions**: Use GitHub Discussions for questions

### Asking Questions

When asking for help:

1. Describe what you're trying to do
2. Show what you've tried
3. Include relevant logs/errors
4. Specify your environment (OS, Docker version, etc.)

## License

By contributing to metaMCP, you agree that your contributions will be licensed under the MIT License.

## Recognition

Contributors will be:
- Listed in CONTRIBUTORS.md
- Mentioned in release notes
- Acknowledged in the README

Thank you for contributing to metaMCP! 🎉
