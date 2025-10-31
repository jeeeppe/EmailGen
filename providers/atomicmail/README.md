# AtomicMail Provider

## Implementation for AtomicMail email service automation

This provider integrates with AtomicMail (https://atomicmail.io) for automated email account creation and testing.

## Overview

AtomicMail is a **personal encrypted email provider** similar to ProtonMail. It offers

- End-to-end encryption for messages
- Zero-access encryption (provider cannot read emails)
- Email aliases for privacy
- AI-powered features (summarization, text-to-speech, writing assistance)
- No phone number required for signup
- Free tier with core features

## Quick Start

```bash
# Copy and configure environment
cp .env.example .env
# Edit .env with any required values

# Run the provider
./run.sh
```

## Features

- [x] Automated account creation with random username generation
- [x] Browser automation with Playwright
- [x] Inbox access verification
- [x] Email sending capability testing
- [x] CAPTCHA detection and reporting
- [x] Screenshot capture at key steps
- [x] Credentials saved to artifacts

## Environment Variables

See `.env.example` for all configuration options:

- `RUN_ID`: Unique identifier for this run
- `HTTP_PROXY`/`HTTPS_PROXY`: Optional proxy configuration
- `CAPTCHA_API_KEY`: Third-party CAPTCHA solver (if needed)
- `HEADLESS`: Run browser in headless mode (default: true)
- `VERIFICATION_TIMEOUT`: Seconds to wait for email (default: 600)

## Known Issues

- May encounter CAPTCHA during signup (detection implemented)
- Rate limiting may apply for multiple account creations
- Encrypted nature means some content may not be accessible via automation

## Implementation Notes

1. **Account Creation**: Generates random usernames (5-30 chars) with emailgen_ prefix
2. **Password Security**: Creates strong 16-character passwords with special characters
3. **Browser Stealth**: Uses anti-detection browser arguments to avoid bot detection
4. **Screenshots**: Captures at homepage, signup form, filled form, CAPTCHA (if present), inbox, and compose
5. **Error Handling**: Comprehensive try-catch blocks with screenshot on failures
6. **Credentials Storage**: Saves email and password to artifacts/credentials.txt

## Artifacts

After running, check the `artifacts/` directory for:

- `result.json`: Standardized output with test results
- Screenshots: Visual captures at key steps
- Logs: Detailed execution information

## Development

To test without Docker:

```bash
pip3 install -r requirements.txt
python3 main.py
```

## Debugging

```bash
# Build image only
docker build -t test-atomicmail .

# Run with custom environment
docker run --rm --env RUN_ID=test-$(date +%s) -v "$(pwd)/artifacts:/app/artifacts" test-atomicmail

# Interactive shell
docker run -it --entrypoint /bin/bash test-atomicmail
```
