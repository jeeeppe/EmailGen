# VS Code Workspace Setup

This workspace is optimized for AI-assisted development with Claude Code, GitHub Copilot, and other AI tools.

## Quick Start

### Opening the Workspace

1. **Recommended**: Open VS Code and select `File > Open Workspace from File...`
   - Navigate to and select `emailgen.code-workspace`
   - This loads all workspace-specific settings and tasks

2. **Alternative**: Open the folder directly
   - The `.vscode/settings.json` will still apply basic settings

## Features

### AI Tool Compatibility

- **Disabled auto-formatting**: Prevents conflicts with AI-generated code
- **Delayed auto-save**: 3-second delay to avoid interrupting AI tools
- **Disabled aggressive linting**: Reduces noise while AI is generating code
- **Smart suggestions disabled on commit characters**: Better for AI completions

### Markdown Preview Enhanced

- **Keyboard Shortcut**: `Cmd+Shift+M` opens side-by-side preview
- **GitHub-style rendering**: Familiar markdown appearance
- **Mermaid diagrams**: Supported for flowcharts and diagrams
- **Auto-preview disabled**: Prevents lag with large files

### Task Automation

Built-in tasks accessible via `Cmd+Shift+P > Tasks: Run Task`:

- **Run Provider** (`Cmd+K Cmd+R`): Execute provider's run.sh
- **Build Docker Image** (`Cmd+K Cmd+B`): Build provider container
- **View Provider Artifacts** (`Cmd+K Cmd+A`): List artifacts directory
- **Clean Provider Artifacts**: Remove all artifacts

### Debug Configurations

Two Python debug configs are pre-configured:

1. **Python: Current File** - Debug the active Python file
2. **Python: Provider Main** - Debug a specific provider's main.py with .env loaded

### Extension Recommendations

When you open the workspace, VS Code will prompt to install recommended extensions:

- **Essential**: Python, Docker, Markdown Preview Enhanced
- **AI Tools**: GitHub Copilot, Continue
- **Productivity**: GitLens, Path Intellisense, Todo Tree
- **Quality**: Spell Checker, ShellCheck, Markdownlint

## Working with AI Tools

### Claude Code

1. Settings in `.claude/settings.local.json` control permissions
2. Workspace settings prevent save conflicts
3. Use the CLAUDE.md file for context about the project

### GitHub Copilot

1. Suggestions work inline without formatting conflicts
2. Tab completion won't trigger unwanted formatting
3. Comments are preserved for better context

### Continue.dev

1. Compatible with the workspace settings
2. Can read the project structure without interference
3. Works well with the disabled formatters

## File Organization

```EmailGen/
├── emailgen.code-workspace    # Main workspace file (open this)
├── .vscode/
│   ├── settings.json          # Folder-level settings
│   ├── extensions.json        # Extension recommendations
│   ├── keybindings.json       # Custom keyboard shortcuts
│   └── python.code-snippets   # Project snippets
├── .editorconfig              # Cross-editor consistency
├── .claude/
│   └── settings.local.json    # Claude Code permissions
└── CLAUDE.md                  # AI context documentation
```

## Preventing Save Conflicts

The workspace is configured to prevent common save conflicts:

1. **Format on Save**: Disabled globally
2. **Trim Whitespace**: Disabled to preserve AI formatting
3. **Final Newline**: Not enforced
4. **Auto Save**: Set to 3-second delay
5. **Format on Paste/Type**: Disabled

## Python Development

- Linting is disabled to reduce noise during development
- Formatting providers are set to "none"
- Debug configurations automatically load .env files
- Virtual environments are not auto-activated (manual control)

## Docker Integration

- Container management configured for Debian 13 base
- Bash as default shell for containers
- Docker build/run tasks pre-configured
- Artifacts mounted automatically in tasks

## Tips for AI-Assisted Development

1. **Let AI complete before saving**: The 3-second auto-save delay helps
2. **Use workspace tasks**: Avoid typing repetitive commands
3. **Check CLAUDE.http://claude.md/md**: Contains project-specific AI guidance
4. **Disable Copilot temporarily**: If it conflicts with Claude Code
5. **Use snippets**: Type `provider-main` or `playwright-setup` for templates

## Troubleshooting

### Extensions not loading

- Ensure you opened the `.code-workspace` file, not just the folder
- Run `Developer: Reload Window` command

### Formatting being applied unexpectedly

- Check if another extension is overriding settings
- Verify no global VS Code settings conflict

### Markdown preview not updating

- Manually refresh with `Markdown Preview Enhanced: Refresh Preview`
- Check if auto-preview is disabled in settings

### AI completions being formatted

- Ensure formatOnType is disabled
- Check language-specific formatter settings

## Customization

Feel free to modify `emailgen.code-workspace` for your preferences, but avoid changing:

- Auto-save settings (can break AI tools)

- Format on save settings (causes conflicts)

- Python linting settings (too noisy with stubs)
