# Roo Code Configuration Guide for EmailGen

This guide explains how to configure and use Roo Code with different AI models for the EmailGen project.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Understanding Profiles](#understanding-profiles)
3. [API Key Setup](#api-key-setup)
4. [Profile Details](#profile-details)
5. [Choosing the Right Profile](#choosing-the-right-profile)
6. [Advanced Configuration](#advanced-configuration)
7. [Troubleshooting](#troubleshooting)

## Quick Start

### 1. Install Roo Code Extension

```bash
code --install-extension roocode.roocode
```

### 2. Configure API Keys

```bash
# Copy the template
cp roo-code/configs/.env.example roo-code/configs/.env

# Edit with your API keys
nano roo-code/configs/.env  # or use your preferred editor
```

### 3. Launch with a Profile

```bash
# For free development (recommended to start)
./roo-code/scripts/launch.sh kimi-k2-free

# For production work
./roo-code/scripts/launch.sh api-premium

# For balanced cost/quality
./roo-code/scripts/launch.sh hybrid-balanced
```

### 4. Verify Setup

```bash
# Check configuration
./roo-code/scripts/show-config.sh

# Check API keys
./roo-code/scripts/launch.sh --check
```

## Understanding Profiles

Roo Code uses a **multi-mode system** with three distinct modes:

### Architect Mode
**Purpose:** Strategic planning and architectural decisions

**Behavior:**
- Analyzes requirements and constraints
- Designs system architecture
- Breaks down complex problems
- Plans implementation steps

**Example tasks:**
- "Design the architecture for a new Yahoo Mail provider"
- "Plan how to refactor common code into a base class"
- "Analyze the ProtonMail CAPTCHA handling strategy"

### Code Mode
**Purpose:** Writing and generating code

**Behavior:**
- Implements features and fixes
- Generates boilerplate code
- Refactors existing code
- Writes documentation

**Example tasks:**
- "Implement the signup flow for AtomicMail"
- "Write unit tests for the CAPTCHA solver"
- "Refactor main.py to use a shared browser setup function"

### Act Mode
**Purpose:** Executing well-defined tasks

**Behavior:**
- Follows implementation plans
- Executes repetitive tasks
- Applies patterns consistently
- Completes defined objectives

**Example tasks:**
- "Add screenshot capture to all error handlers"
- "Update all providers to use the new base class"
- "Generate README files for each provider"

## API Key Setup

### Free Models (Recommended Start)

#### 1. Google AI (Gemini)
**Free tier:** 60 requests/minute

```bash
# Get key at: https://makersuite.google.com/app/apikey
GOOGLE_AI_API_KEY=your_key_here
```

**Provides access to:**
- Gemini 2.5 Pro (2M context)
- Gemini 2.5 Flash Preview (fast)

#### 2. OpenRouter (Unified Access)
**Free tier:** Access to multiple free models

```bash
# Get key at: https://openrouter.ai/keys
OPENROUTER_API_KEY=your_key_here
```

**Provides access to:**
- Kimi K2 (free)
- DeepSeek V3 (free)
- Mistral Devstral Small (free)
- Many other models

### Premium Models (Optional)

#### 3. Anthropic (Claude)
**Pricing:** ~$3-15 per 1M tokens

```bash
# Get key at: https://console.anthropic.com/
ANTHROPIC_API_KEY=your_key_here
```

**Provides access to:**
- Claude Sonnet 4 (best reasoning)
- Claude Opus (most capable)

#### 4. OpenAI (GPT)
**Pricing:** ~$10-30 per 1M tokens

```bash
# Get key at: https://platform.openai.com/api-keys
OPENAI_API_KEY=your_key_here
```

**Provides access to:**
- GPT-4 Turbo (strong code generation)
- GPT-4 (reliable)

## Profile Details

### Profile: `kimi-k2-free`

**Cost:** $0 (all free models)

**Configuration:**
- **Architect:** Gemini 2.5 Flash Preview
  - Fast planning with good reasoning
  - 1M context window

- **Code:** DeepSeek V3
  - Excellent code generation
  - Strong Python/Playwright knowledge

- **Act:** Kimi K2
  - 65.8% SWE-bench accuracy (beats GPT-4)
  - Excellent at execution tasks

**Best for:**
- Learning and experimentation
- Daily development work
- Non-critical features
- Testing Roo Code capabilities

**Limitations:**
- May struggle with very complex architecture
- Rate limits on free tiers
- Slightly lower quality than premium

**Example usage:**
```bash
./roo-code/scripts/launch.sh kimi-k2-free
```

### Profile: `api-premium`

**Cost:** $$$ (paid API calls)

**Configuration:**
- **Architect:** Claude Sonnet 4
  - Best-in-class reasoning
  - Exceptional planning

- **Code:** GPT-4 Turbo
  - High-quality code generation
  - Strong refactoring

- **Act:** Claude Sonnet 4
  - Most reliable execution
  - Excellent error handling

**Best for:**
- Production features
- Complex refactoring
- Critical bug fixes
- Client/stakeholder demos

**Cost estimation:**
- Small task: ~$0.10-0.50
- Medium feature: ~$1-5
- Large refactor: ~$5-20

**Example usage:**
```bash
./roo-code/scripts/launch.sh api-premium
```

### Profile: `hybrid-balanced`

**Cost:** $ (mixed, ~70% savings vs all-premium)

**Configuration:**
- **Architect:** Claude Sonnet 4 (paid)
  - Premium planning ensures quality

- **Code:** DeepSeek V3 (free)
  - Free code generation

- **Act:** Kimi K2 (free)
  - Free execution

**Strategy:**
> "Pay for thinking, get execution for free"

**Best for:**
- Daily production development
- Most common use case
- Best cost/quality balance
- Sustainable long-term use

**Example usage:**
```bash
./roo-code/scripts/launch.sh hybrid-balanced
```

### Profile: `cost-optimized`

**Cost:** $0 (all free)

**Configuration:**
- **Architect:** Gemini 2.5 Flash Preview
  - Fast free planning

- **Code:** Mistral Devstral Small
  - Optimized for small tasks

- **Act:** Kimi K2
  - Free execution

**Best for:**
- Bulk operations
- Documentation generation
- Test writing
- Code style fixes
- Large-scale refactoring

**Example usage:**
```bash
./roo-code/scripts/launch.sh cost-optimized
```

### Profile: `emailgen-development`

**Cost:** $0 (all free)

**Configuration:**
- **Architect:** Gemini 2.5 Pro
  - 2M context for analyzing providers

- **Code:** DeepSeek V3
  - Excellent Playwright knowledge

- **Act:** Kimi K2
  - Follows provider patterns well

**Special features:**
- Pre-loaded with EmailGen context
- Custom system prompts for providers
- Browser automation best practices
- CAPTCHA handling guidelines

**Best for:**
- EmailGen provider development
- Understanding the codebase
- Implementing new providers
- Debugging automation issues

**Example usage:**
```bash
./roo-code/scripts/launch.sh emailgen-development
```

## Choosing the Right Profile

### Decision Tree

```
START: What are you working on?
│
├─ Learning/Experimenting?
│  └─ Use: kimi-k2-free
│
├─ New provider implementation?
│  └─ Use: emailgen-development
│
├─ Production feature?
│  │
│  ├─ Complex architecture needed?
│  │  └─ Use: api-premium or hybrid-balanced
│  │
│  └─ Following existing pattern?
│     └─ Use: kimi-k2-free or hybrid-balanced
│
├─ Bulk operations (tests, docs)?
│  └─ Use: cost-optimized
│
└─ Critical bug fix?
   └─ Use: api-premium
```

### By Task Type

| Task | Recommended Profile | Reasoning |
|------|-------------------|-----------|
| Implement new provider | `emailgen-development` | Pre-configured context |
| Complex refactoring | `api-premium` | Need best planning |
| Add tests to all providers | `cost-optimized` | Repetitive, bulk task |
| Debug CAPTCHA issue | `hybrid-balanced` | Need good planning + execution |
| Generate documentation | `cost-optimized` | Bulk, straightforward |
| New architecture design | `api-premium` | Critical decisions |
| Daily development | `kimi-k2-free` | General work |
| Following existing pattern | `kimi-k2-free` | Well-defined task |

### By Budget

| Budget | Primary Profile | Alternative |
|--------|----------------|-------------|
| $0/month | `kimi-k2-free` | `cost-optimized` |
| $10-50/month | `hybrid-balanced` | `kimi-k2-free` |
| $50+/month | `api-premium` | `hybrid-balanced` |

## Advanced Configuration

### Creating Custom Profiles

1. Copy an existing profile:
```bash
cp roo-code/profiles/hybrid-balanced.json roo-code/profiles/my-custom.json
```

2. Edit the configuration:
```json
{
  "name": "My Custom Profile",
  "description": "Custom configuration for my workflow",
  "costLevel": "medium",
  "architect": {
    "provider": "anthropic",
    "model": "claude-sonnet-4-20250514",
    "apiKeyEnv": "ANTHROPIC_API_KEY",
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

3. Launch with your custom profile:
```bash
./roo-code/scripts/launch.sh my-custom
```

### Using Direct Moonshot API

Instead of OpenRouter, use Moonshot's API directly:

1. Get API key from https://platform.moonshot.ai

2. Add to `.env`:
```bash
MOONSHOT_API_KEY=your_key_here
```

3. Create profile with direct access:
```json
{
  "act": {
    "provider": "openai-compatible",
    "baseURL": "https://api.moonshot.cn/v1",
    "model": "kimi-k2-0905",
    "apiKeyEnv": "MOONSHOT_API_KEY"
  }
}
```

### Temperature Settings

Temperature controls randomness (0.0 = deterministic, 1.0 = creative):

- **Architect mode:** 0.7 (balance creativity and logic)
- **Code mode:** 0.4 (mostly deterministic, slightly creative)
- **Act mode:** 0.3 (very deterministic, follow plans exactly)

Adjust based on your needs:
```json
{
  "architect": {
    "temperature": 0.9  // More creative architecture
  },
  "code": {
    "temperature": 0.2  // Very consistent code
  }
}
```

## Troubleshooting

### Issue: "Roo Code extension not found"

**Solution:**
```bash
# Install the extension
code --install-extension roocode.roocode

# Verify installation
code --list-extensions | grep roocode
```

### Issue: "API key invalid"

**Solution:**
```bash
# Check your keys
./roo-code/scripts/launch.sh --check

# Verify .env file exists
ls -la roo-code/configs/.env

# Re-generate keys from provider dashboard
```

### Issue: "Kimi K2 not appearing in model list"

**Solution:**
1. Update Roo Code to latest version
2. Use OpenRouter instead of direct API
3. Check OpenRouter API key is configured

### Issue: "Rate limit exceeded"

**Solution:**
1. Switch to a different provider
2. Use premium API (higher limits)
3. Wait for rate limit to reset (usually 1 minute)
4. Spread work across multiple API keys

### Issue: "Poor code quality with free models"

**Solution:**
1. Switch to `hybrid-balanced` profile
2. Use premium for Architect mode (planning)
3. Keep free models for Code/Act
4. Provide more detailed prompts

### Issue: "Context too large" error

**Solution:**
1. Use Gemini 2.5 Pro (2M context) in Architect mode
2. Clear context between major tasks
3. Focus on specific files with @mentions
4. Break large tasks into smaller steps

### Issue: "Slow response times"

**Solution:**
1. Use Flash/Fast model variants
2. Switch to `cost-optimized` profile
3. Reduce context size
4. Use more specific prompts

## Best Practices

### 1. Start with Free Models

Begin with `kimi-k2-free` to:
- Learn Roo Code features
- Understand your workflow
- Test capabilities
- Avoid unnecessary costs

Upgrade to premium only when:
- Working on critical features
- Free models aren't sufficient
- Cost is justified by value

### 2. Use Hybrid for Production

The `hybrid-balanced` profile is ideal for most production work:
- Premium planning ensures quality
- Free execution keeps costs low
- Best balance for daily use

### 3. Match Profile to Task

Don't use `api-premium` for simple tasks:
```bash
# Wrong: Expensive for simple task
./roo-code/scripts/launch.sh api-premium
# Task: "Add a comment to this function"

# Right: Free model is sufficient
./roo-code/scripts/launch.sh kimi-k2-free
# Task: "Add a comment to this function"
```

### 4. Leverage Mode Switching

Guide Roo Code to use appropriate modes:
```
"First, use Architect mode to design the solution
Then, use Code mode to implement the core logic
Finally, use Act mode to add tests and documentation"
```

### 5. Monitor Costs

If using premium APIs:
```bash
# Check usage regularly
# OpenAI: https://platform.openai.com/usage
# Anthropic: https://console.anthropic.com/settings/usage

# Set billing alerts
# Switch to free models when approaching limits
```

### 6. Keep Context Focused

```
# Good: Specific context
"@file:providers/protonmail/main.py
Help me fix the CAPTCHA handling in this file"

# Bad: Too broad
"Help me understand the entire codebase"
```

## Next Steps

1. **Set up API keys:**
   ```bash
   cp roo-code/configs/.env.example roo-code/configs/.env
   # Add your keys
   ```

2. **Start with free profile:**
   ```bash
   ./roo-code/scripts/launch.sh kimi-k2-free
   ```

3. **Try a sample task:**
   - Open Roo Code in VS Code sidebar
   - Ask: "Explain the provider architecture in EmailGen"
   - Observe how modes work together

4. **Experiment with profiles:**
   ```bash
   # Try different profiles
   ./roo-code/scripts/launch.sh emailgen-development
   ./roo-code/scripts/launch.sh hybrid-balanced
   ```

5. **Create your workflow:**
   - Identify your most common tasks
   - Choose appropriate profiles
   - Create custom profile if needed

## Resources

- [Roo Code GitHub](https://github.com/RooCodeInc/Roo-Code)
- [Kimi K2 Documentation](https://github.com/MoonshotAI/Kimi-K2)
- [OpenRouter Docs](https://openrouter.ai/docs)
- [Moonshot Platform](https://platform.moonshot.ai/docs)

## Support

For issues or questions:
1. Check this guide's [Troubleshooting](#troubleshooting) section
2. Review the [main README](../README.md)
3. Check Roo Code GitHub issues
4. Consult provider documentation (OpenAI, Anthropic, etc.)