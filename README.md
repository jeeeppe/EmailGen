# EmailGen

This repo contains requirements and per-provider templates for evaluating email providers with automated or assisted sign-up and basic email operations using Debian 13 (native or via Docker).

- Read `REQUIREMENTS.md` for goals, scope, and acceptance criteria.
- Each provider in `providers/<name>` is a self-contained, deployable unit:
  - Dockerfile (Debian 13–compatible base)
  - run.sh (entrypoint that builds and runs the container)
  - main.py (stub flow to be implemented)
  - .env.example (configuration keys)
  - artifacts/ (outputs: logs, screenshots, result.json)
  - result.json (copied after a run for convenience)

## Quick start (generic)

1. Choose a provider folder, e.g. `providers/protonmail`.
2. Copy `.env.example` to `.env` and fill values.
3. Run the script:

```bash
./run.sh
```

Artifacts and `result.json` will appear in the provider folder.

> Debian 13 inside Docker is accepted. Keep all tools and models inside the container.
>
> There is now a VPN configuration available for providers that require it. See `VPN.md` for details. MullvadVPN with WireGuard is recommended.
> See `providers/vpn` for an example implementation.

## AI-Powered Development with Continue

This project is configured with [Continue](https://continue.dev/), an AI assistant that dramatically speeds up development. Continue understands the entire EmailGen codebase and provides context-aware assistance.

### Why Continue for EmailGen?

**Without Continue:** Debug failed signups by manually checking logs, rebuilding Docker images, and copying patterns between providers (30-45 minutes per issue).

**With Continue:** Get instant fixes by asking `@file:main.py Why is signup failing?` - Continue analyzes your code, compares with working providers, and provides the exact fix (2-5 minutes).

### Key Features

#### 1. Docker Integration

Use slash commands instead of memorizing Docker commands:

- `/docker-build` - Build current provider image
- `/docker-run` - Run with proper mounts
- `/docker-logs` - View recent container logs
- `/view-screenshots` - Open captured artifacts

#### 2. Context-Aware Code Assistance

Continue knows your patterns across all providers:

```bash
  @codebase How does ProtonMail handle CAPTCHAs? Apply to AtomicMail.
```

## Get working code instantly adapted to your provider's structure

### 3. Intelligent Debugging

```bash
  @exec Why did the last run fail?
```

## Continue analyzes Docker logs, screenshots, and code to pinpoint issues with specific fixes

### 4. Pattern Library

Continue remembers what works:

- Playwright stealth settings from ProtonMail
- CAPTCHA handling from successful providers
- Docker optimizations that speed up builds
- Selector strategies that avoid detection

### Quick Start with Continue

1. **Install Continue Extension**

   ```bash
   code --install-extension continue.continue
   ```

2. **Open EmailGen in VS Code**

   ```bash
   code emailgen.code-workspace
   ```

3. **Configure API Keys** (optional, for cloud models)
   - Edit `.continue/config.json`
   - Add your Anthropic/OpenAI keys

4. **Start Using Continue**
   - Press `Cmd+L` for AI chat
   - Press `Cmd+I` to edit code with AI
   - Use `Tab` for smart completions

### Real Impact

| Task | Traditional | With Continue | Time Saved |
|------|------------|---------------|------------|
| Debug failed signup | 30-45 min | 5-10 min | 75% |
| Add CAPTCHA handling | 2-3 hours | 15-20 min | 90% |
| Fix Docker builds | 20-30 min | 2-3 min | 90% |
| Complete new provider | 1-2 days | 2-4 hours | 85% |

### Example: Fixing AtomicMail

```bash
# Navigate to provider
cd providers/atomicmail
code .

# In Continue (Cmd+L):
@file:main.py This provider is incomplete. What's missing compared to ProtonMail?

# Continue analyzes and reports:
# - Missing email sending function (test_send_email)
# - Incomplete inbox navigation (needs retry logic)
# - CAPTCHA detected but not handled
# - Result JSON missing required fields
# Then provides exact code to add each feature
```

### Custom Commands for EmailGen

Continue is pre-configured with EmailGen-specific commands:

- `test-provider` - Full test workflow for current provider
- `debug-playwright` - Fix automation and selector issues
- `implement-provider` - Step-by-step new provider guide
- `captcha-solver` - OCR and API integration help
- `docker-optimize` - Improve Dockerfile performance

See `.continue/config.json` for full configuration.

## Project structure

- `providers/`: Each subfolder is a provider implementation.
- `REQUIREMENTS.md`: Project goals, scope, and acceptance criteria.
- `VPN.md`: VPN configuration instructions.
- `.continue/`: AI assistant configuration and prompts
- `CLAUDE.md`: Project context for AI tools

## Tree

```bash
.
├── PROVIDERS.md
├── REQUIREMENTS.md
├── TESTING.md
├── VPN.md
└── providers
    ├── VPNs
    │   ├── artifacts
    │   ├── .env.example
    │   ├── Dockerfile
    │   ├── main.py # VPN setup example
    │   └── run.sh # VPN setup example
    ├── example_provider
    │   ├── artifacts
    │   ├── .env.example
    │   ├── Dockerfile
    │   ├── main.py
    │   └── run.sh
    └── protonmail
        ├── artifacts
        ├── .env.example
        ├── Dockerfile
        ├── main.py
        └── run.sh
```

## Contributing
