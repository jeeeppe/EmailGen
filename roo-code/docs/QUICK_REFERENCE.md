# Roo Code Quick Reference

## Common Commands

### Launch Roo Code

```bash
# With free models (recommended start)
./roo-code/scripts/launch.sh kimi-k2-free

# With balanced profile (daily work)
./roo-code/scripts/launch.sh hybrid-balanced

# With premium models (critical work)
./roo-code/scripts/launch.sh api-premium

# With EmailGen-specific config
./roo-code/scripts/launch.sh emailgen-development

# With workspace
./roo-code/scripts/launch.sh kimi-k2-free --workspace
```

### Check Configuration

```bash
# Show current config
./roo-code/scripts/show-config.sh

# List all profiles
./roo-code/scripts/launch.sh --list

# Show profile details
./roo-code/scripts/launch.sh --info kimi-k2-free

# Check API keys
./roo-code/scripts/launch.sh --check
```

## Profile Quick Guide

| Profile | Cost | Best For |
|---------|------|----------|
| `kimi-k2-free` | $0 | Learning, daily dev |
| `api-premium` | $$$ | Production, critical |
| `hybrid-balanced` | $ | Daily production work |
| `cost-optimized` | $0 | Bulk operations |
| `emailgen-development` | $0 | EmailGen providers |

## Mode Guide

### Architect Mode

**Use for:** Planning, architecture, design decisions

**Example prompts:**

- "Design the architecture for a new provider"
- "Plan how to refactor the CAPTCHA handling"
- "Break down this feature into implementation steps"

### Code Mode

**Use for:** Writing code, refactoring, implementation

**Example prompts:**

- "Implement the signup flow for Yahoo Mail"
- "Refactor main.py to use a base class"
- "Fix the timeout handling in this function"

### Act Mode

**Use for:** Executing plans, repetitive tasks

**Example prompts:**

- "Add screenshot capture to all error handlers"
- "Generate tests for all providers"
- "Update documentation in all README files"

## Setup Checklist

- [ ] Install Roo Code: `code --install-extension roocode.roocode`
- [ ] Copy env template: `cp roo-code/configs/.env.example roo-code/configs/.env`
- [ ] Add API keys to `.env`
- [ ] Check config: `./roo-code/scripts/launch.sh --check`
- [ ] Launch: `./roo-code/scripts/launch.sh kimi-k2-free`

## API Keys Required

### Minimum (Free)

- `GOOGLE_AI_API_KEY` - Get at https://makersuite.google.com/app/apikey
- `OPENROUTER_API_KEY` - Get at https://openrouter.ai/keys

### Optional (Premium)

- `ANTHROPIC_API_KEY` - Get at https://console.anthropic.com/
- `OPENAI_API_KEY` - Get at https://platform.openai.com/api-keys

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Extension not found | `code --install-extension roocode.roocode` |
| API key invalid | Check `.env` file and key validity |
| Rate limited | Wait 1 minute or switch profile |
| Slow response | Use `cost-optimized` profile |
| Poor quality | Switch to `hybrid-balanced` or `api-premium` |

## Cost Estimates

| Profile | Small Task | Feature | Refactor |
|---------|-----------|---------|----------|
| `kimi-k2-free` | $0 | $0 | $0 |
| `hybrid-balanced` | $0.05 | $0.50 | $2 |
| `api-premium` | $0.20 | $2 | $10 |

## Best Practices

1. **Start free:** Begin with `kimi-k2-free`
2. **Match task to profile:** Don't use premium for simple tasks
3. **Use hybrid for production:** Best balance of cost and quality
4. **Guide mode switching:** Tell Roo Code which mode to use
5. **Keep context focused:** Use @file mentions
6. **Monitor costs:** Set billing alerts if using premium

## Common Tasks

### Implement New Provider

```bash
./roo-code/scripts/launch.sh emailgen-development

# In Roo Code:
"Analyze the ProtonMail provider implementation,
then use that pattern to implement Yahoo Mail provider"
```

### Debug Issue

```bash
./roo-code/scripts/launch.sh hybrid-balanced

# In Roo Code:
"@file:providers/protonmail/main.py
The CAPTCHA handling is failing at line 145.
Debug and fix the issue."
```

### Refactor Code

```bash
./roo-code/scripts/launch.sh cost-optimized

# In Roo Code:
"Extract common browser setup code from all providers
into a shared base class in utils/browser.py"
```

### Add Tests

```bash
./roo-code/scripts/launch.sh cost-optimized

# In Roo Code:
"Generate pytest unit tests for all functions in
providers/protonmail/main.py"
```

## Files and Directories

```bash
roo-code/
├── README.md                    # Main documentation
├── configs/
│   ├── .env.example            # API key template
│   └── .env                    # Your API keys (create this)
├── profiles/
│   ├── api-premium.json        # Premium profile
│   ├── kimi-k2-free.json       # Free profile
│   ├── hybrid-balanced.json    # Balanced profile
│   ├── cost-optimized.json     # Cost-focused profile
│   └── emailgen-development.json  # EmailGen-specific
├── scripts/
│   ├── launch.sh               # Launch Roo Code
│   └── show-config.sh          # Show current config
└── docs/
    ├── CONFIGURATION_GUIDE.md  # Detailed guide
    └── QUICK_REFERENCE.md      # This file
```

## Model Comparison

| Model | Provider | Cost | SWE-bench | Best For |
|-------|----------|------|-----------|----------|
| Claude Sonnet 4 | Anthropic | $$$ | 65%+ | Planning |
| Kimi K2 | Moonshot | Free | 65.8% | Execution |
| GPT-4 Turbo | OpenAI | $$$ | 54.6% | Code Gen |
| DeepSeek V3 | OpenRouter | Free | ~60% | Code Gen |
| Gemini 2.5 Pro | Google | Free | ~55% | Planning |

## Support Resources

- Configuration Guide: `roo-code/docs/CONFIGURATION_GUIDE.md`
- Main README: `roo-code/README.md`
- Roo Code GitHub: https://github.com/RooCodeInc/Roo-Code
- Kimi K2 Docs: https://github.com/MoonshotAI/Kimi-K2

## Quick Tips

- **Save money:** Use `kimi-k2-free` for 90% of tasks
- **Quality matters:** Use `api-premium` for critical decisions
- **Best balance:** `hybrid-balanced` for daily production
- **Bulk work:** `cost-optimized` for repetitive tasks
- **EmailGen work:** `emailgen-development` for providers
