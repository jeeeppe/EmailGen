# Mailinator Provider

Implementation for Mailinator (https://www.mailinator.com) public inbox email testing service.

## Overview

Mailinator is a **less reliable email provider** designed for testing:
- Public inboxes accessible by anyone
- No signup or authentication required
- Receive-only service (no sending)
- Email and SMS workflow testing platform
- Free tier with public access
- API available for paid plans

## Quick Start

```bash
# Copy and configure environment (optional)
cp .env.example .env

# Run the provider
./run.sh
```

## Features

- [x] Instant inbox access (no signup)
- [x] Random email address generation
- [x] Public inbox navigation
- [x] Email monitoring and extraction
- [x] Email content viewing
- [x] Optional API integration (with key)
- [x] Screenshot capture workflow
- [ ] Sending capability (not supported by Mailinator)

## Implementation Details

### Email Address System
- Format: `anything@mailinator.com`
- All addresses are public - anyone can access them
- Generated with pattern: `emailgen_xxxxxxxx@mailinator.com`

### Inbox Access
1. Navigate to mailinator.com
2. Enter inbox name (username part of email)
3. Click GO to access inbox
4. No authentication required

### Email Monitoring
- Polls inbox for new emails
- Extracts sender and subject
- Can click to view email content
- Saves email list to JSON

### API Support
- Optional API access with `MAILINATOR_API_KEY`
- Provides programmatic inbox access
- Requires paid subscription

## Environment Variables

See `.env.example` for configuration:

- `RUN_ID`: Unique identifier for this run
- `HEADLESS`: Run browser in headless mode (default: true)
- `VERIFICATION_TIMEOUT`: Seconds to wait for emails (default: 60)
- `MAILINATOR_API_KEY`: Optional API key for programmatic access
- `HTTP_PROXY`/`HTTPS_PROXY`: Optional proxy configuration

## Known Characteristics

- **Public Access**: Anyone can view any inbox
- **No Privacy**: Not suitable for sensitive data
- **Receive Only**: Cannot send emails
- **Testing Focus**: Designed for QA/development
- **Free Tier**: Limited features, public inboxes only

## Artifacts

After running, check the `artifacts/` directory for:

- `result.json`: Standardized test results
- `email_address.txt`: Generated public inbox address
- `received_emails.json`: List of emails found (if any)
- `api_response.json`: API response (if API key provided)
- Screenshots:
  - `1_homepage.png`: Mailinator homepage
  - `2_entered_inbox.png`: Inbox name entered
  - `3_inbox_loaded.png`: Inbox page loaded
  - `4_inbox_with_emails.png` or `4_empty_inbox.png`: Inbox state
  - `5_email_content.png`: Opened email (if available)

## Development

To test without Docker:

```bash
pip3 install -r requirements.txt
python3 main.py
```

## Debugging

```bash
# Build image only
docker build -t test-mailinator .

# Run with API key
docker run --rm --env MAILINATOR_API_KEY=your_key -v "$(pwd)/artifacts:/app/artifacts" test-mailinator

# Interactive shell
docker run -it --entrypoint /bin/bash test-mailinator
```

## Security Notice

⚠️ **Important**

**Mailinator inboxes are completely public. Do not use for**:

- Personal information
- Passwords or credentials
- Sensitive business data
- Production systems

This service is intended for testing workflows only.
