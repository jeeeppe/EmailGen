# Roo Code Configuration System

This directory contains configuration profiles for Roo Code integration with the EmailGen project.

## Overview

Roo Code is a VS Code extension that provides AI-powered code assistance with multi-mode configuration. This system allows you to:

- Switch between different AI providers (API keys vs. Kimi K2 engine)
- Configure different models for different modes (Architect, Code, Act)
- Launch Roo Code with project-specific settings
- Manage costs by using free or paid models

## Directory Structure

```bash
# Directory structure
roo-code/
├── configs/          # Roo Code configuration files
│   ├── api-based/    # API key-based configurations
│   └── kimi-k2/      # Kimi K2 engine configurations
├── profiles/         # Complete profile configurations
├── scripts/          # Launcher and utility scripts
├── docs/             # Documentation
└── README.md         # This file
```

## Available Profiles

### 1. API-Based Profile (Premium)

**File:** `profiles/api-premium.json`

Uses paid API keys for maximum performance:

- **Architect Mode:** Claude Sonnet 4 (for planning)
- **Code Mode:** GPT-4 Turbo (for code generation)
- **Act Mode:** Claude Sonnet 4 (for execution)

**Best for:** Production work, complex refactoring, critical features

### 2. Kimi K2 Profile (Free)

**File:** `profiles/kimi-k2-free.json`

Uses Kimi K2 open-source model:

- **Architect Mode:** Gemini 2.5 Flash Preview (free)
- **Code Mode:** DeepSeek V3 (free)
- **Act Mode:** Kimi K2 (free, excellent for execution)

**Best for:** Development, testing, experimentation

### 3. Hybrid Profile (Balanced)

**File:** `profiles/hybrid-balanced.json`

Mixes free and paid models:

- **Architect Mode:** Claude Sonnet 4 (paid, for strategic planning)
- **Code Mode:** DeepSeek V3 (free)
- **Act Mode:** Kimi K2 (free)

**Best for:** Daily development with critical planning needs

### 4. Cost-Optimized Profile

**File:** `profiles/cost-optimized.json`

All free models:

- **Architect Mode:** Gemini 2.5 Flash Preview
- **Code Mode:** Mistral Devstral Small
- **Act Mode:** Kimi K2

**Best for:** Large-scale refactoring, bulk operations

## Quick Start

### 1. Install Roo Code Extension

```bash
    code --install-extension roocode.roocode
```

### 2. Configure API Keys

Copy the environment template and add your keys:

```bash
API_KEYS_DIR=roo-code/configs

cp roo-code/configs/.env.example roo-code/configs/.env
# Edit .env with your API keys
```

### 3. Launch with a Profile

```bash
# Use the launcher script
./roo-code/scripts/launch.sh api-premium

# Or manually set profile
./roo-code/scripts/launch.sh kimi-k2-free

```

### 4. Verify Configuration

```bash
# Check current configuration
./roo-code/scripts/show-config.sh
```

## Configuration Details

### Environment Variables

Create `roo-code/configs/.env`:

```bash
# OpenAI API Key (for GPT models)
OPENAI_API_KEY=sk-...

# Anthropic API Key (for Claude models)
ANTHROPIC_API_KEY=sk-ant-...

# OpenRouter API Key (for multiple models)
OPENROUTER_API_KEY=sk-or-...

# Moonshot AI API Key (for Kimi K2)
MOONSHOT_API_KEY=sk-...

# Google AI API Key (for Gemini)
GOOGLE_AI_API_KEY=...
```

### Kimi K2 Configuration

To use Kimi K2 in Roo Code:

1. **Get API Access:**

   - Sign up at https://platform.moonshot.ai
   - Generate API key
   - Or use OpenRouter for unified access

2. **Configure OpenRouter:**
  
  ```json
   {
     "provider": "openrouter",
     "apiKey": "your-openrouter-key",
     "model": "moonshotai/kimi-k2"
   }
```

3. **Or use Direct Moonshot API:**

```json
   {
     "provider": "openai-compatible",
     "baseURL": "https://api.moonshot.cn/v1",
     "apiKey": "your-moonshot-key",
     "model": "kimi-k2-0905"
   }
```

## Mode Descriptions

### Architect Mode

**Purpose:** Strategic planning, architecture decisions, task breakdown

**Recommended Models:**

- Claude Sonnet 4 (best reasoning)
- Gemini 2.5 Pro (massive context)
- Gemini 2.5 Flash Preview (free, fast)

**Usage:** High-level design, system architecture, complex problem decomposition

### Code Mode

**Purpose:** Code generation, implementation, refactoring

**Recommended Models:**

- GPT-4 Turbo (best code quality)
- DeepSeek V3 (free, excellent for code)
- Claude Sonnet 4 (strong reasoning)

**Usage:** Writing new features, refactoring, code fixes

### Act Mode

**Purpose:** Executing well-defined plans, task completion

**Recommended Models:**

- Kimi K2 (excellent execution, free)
- Claude Sonnet 4 (reliable)
- DeepSeek V3 (fast, free)

**Usage:** Following architectural plans, implementing defined tasks

## Usage Examples

### Example 1: Implement New Provider

```bash
# Launch with hybrid profile (strategic planning + cost-effective execution)
./roo-code/scripts/launch.sh hybrid-balanced

# In Roo Code chat:
# "I need to implement a new email provider for Yahoo Mail.
#  Use Architect mode to plan the implementation, then
#  execute it following the existing provider pattern."
```

### Example 2: Refactor Codebase

```bash
# Launch with cost-optimized profile (free models for large-scale work)
./roo-code/scripts/launch.sh cost-optimized

# In Roo Code chat:
# "Refactor all provider main.py files to use a shared base class.
#  Analyze the common patterns first, then apply systematically."
```

### Example 3: Debug Complex Issue

```bash
# Launch with API premium profile (best models for complex debugging)
./roo-code/scripts/launch.sh api-premium

# In Roo Code chat:
# "The ProtonMail CAPTCHA handling is failing. Debug the issue
#  and implement a robust solution."
```

## Best Practices

### 1. Choose the Right Profile

- **Complex Architecture:** Use `api-premium` or `hybrid-balanced`
- **Daily Development:** Use `kimi-k2-free` or `cost-optimized`
- **Bulk Operations:** Use `cost-optimized`
- **Critical Features:** Use `api-premium`

### 2. Leverage Mode Switching

Roo Code can automatically switch between modes based on task complexity. Guide it:

```bash
  "First, use Architect mode to plan this feature [planning]
  Then, use Code mode to implement the core logic [coding]
  Finally, use Act mode to add tests and documentation [execution]"
```

### 3. Context Management

- Keep context focused on relevant files
- Use `@file` mentions for specific context
- Clear context between major tasks

### 4. Cost Optimization

For the EmailGen project specifically:

- Use free models for provider implementations (follow existing patterns)

- Use premium models for new architecture decisions

- Use Kimi K2 for repetitive tasks (adding tests, documentation)

## Troubleshooting

### Issue: Kimi K2 not appearing in model list

**Solution:** Update Roo Code extension to latest version, or use OpenRouter

### Issue: API keys not working

**Solution:** Verify `.env` file is in correct location and keys are valid

### Issue: Slow response times

**Solution:** Switch to Flash/Fast models in `Code` and `Act` modes

### Issue: Poor code quality with free models

**Solution:** Use hybrid profile - premium for planning, free for execution

## Integration with EmailGen

### Project-Specific Settings

The `profiles/emailgen-*.json` files contain EmailGen-specific configurations:

- Pre-loaded context about provider architecture
- Custom system prompts for email automation
- Browser automation best practices
- CAPTCHA handling guidelines

### Workspace Integration

Launch Roo Code with EmailGen workspace:

```bash
# This will load the emailgen.code-workspace with Roo Code
./roo-code/scripts/launch-workspace.sh kimi-k2-free
```

## Performance Comparison

Based on SWE-bench Verified (real GitHub issue solving):

| Model | Accuracy | Cost | Best For |
|-------|----------|------|----------|
| Claude Sonnet 4 | 65%+ | $$$ | Planning, Complex |
| Kimi K2 | 65.8% | Free | Execution, Coding |
| GPT-4 Turbo | 54.6% | $$$ | Code Generation |
| DeepSeek V3 | ~60% | Free | Code Generation |
| Gemini 2.5 Flash | ~55% | Free | Fast Planning |

## Advanced Configuration

### Custom Profiles

Create your own profile in `profiles/custom.json`:

```json
{
  "name": "My Custom Profile",
  "architect": {
    "provider": "anthropic",
    "model": "claude-sonnet-4",
    "temperature": 0.7
  },
  "code": {
    "provider": "openrouter",
    "model": "deepseek/deepseek-coder-v3",
    "temperature": 0.4
  },
  "act": {
    "provider": "openrouter",
    "model": "moonshotai/kimi-k2",
    "temperature": 0.3
  }
}
```

### Environment-Specific Configs

- `configs/development.json` - For local development
- `configs/production.json` - For production deployments
- `configs/testing.json` - For testing and CI/CD

## Resources

- [Roo Code Documentation](https://github.com/RooCodeInc/Roo-Code)
- [Kimi K2 Model Card](https://github.com/MoonshotAI/Kimi-K2)
- [Moonshot AI Platform](https://platform.moonshot.ai)
- [OpenRouter API](https://openrouter.ai)

## Support

For issues or questions:

1. Check the troubleshooting section above
2. Review Roo Code GitHub issues
3. Check Moonshot AI documentation for Kimi K2
4. Consult the EmailGen project documentation
