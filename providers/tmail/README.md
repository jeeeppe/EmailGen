# tmail Provider

# Implementation for tmail (https://tmail.link) disposable email service.

## Overview

tmail is a **disposable email provider** that offers:

- Instant temporary email addresses
- No signup or registration required
- Short-lived mailboxes for privacy
- Quick email generation for testing
- European servers (Finland)

## Quick Start

```bash
# Copy and configure environment (optional, works with defaults)
cp .env.example .env

# Run the provider
./run.sh
```

## Features

- [x] Instant email address display
- [x] No signup required
- [x] Email address change/refresh
- [x] Inbox monitoring
- [x] Email content viewing
- [x] Screenshot capture workflow
- [ ] Sending capability (typically not supported)

## Implementation Details

### Email Address System

- Format: `firstname.lastname@tmail.link`
- Auto-generated on page load
- Can be changed/refreshed
- Temporary and disposable nature

### Inbox Access

1. Navigate to tmail.link
2. Email address displayed immediately
3. Click to open inbox
4. No authentication needed

### Email Monitoring

- Polls inbox for new emails
- Extracts sender and subject
- Can view email content
- Saves email list to JSON

### Temporary Nature

- Mailboxes are short-lived
- Used for one-time verifications
- No long-term storage

## Environment Variables

See `.env.example` for configuration:

- `RUN_ID`: Unique identifier for this run
- `HEADLESS`: Run browser in headless mode (default: true)
- `VERIFICATION_TIMEOUT`: Seconds to wait for emails (default: 60)
- `HTTP_PROXY`/`HTTPS_PROXY`: Optional proxy configuration

## Known Characteristics

- **Instant Access**: No barriers to entry
- **Disposable**: Temporary addresses for privacy
- **European Hosting**: Servers in Finland
- **No Authentication**: Anonymous usage
- **High Fraud Risk**: Often blocked by platforms

## Artifacts

After running, check the `artifacts/` directory for:

- `result.json`: Standardized test results
- `email_address.txt`: Generated email address
- `received_emails.json`: List of received emails (if any)
- Screenshots:
  - `1_homepage.png`: Initial tmail page
  - `2_email_displayed.png`: With email address shown
  - `3_email_changed.png`: After changing address (if done)
  - `4_inbox_opened.png`: Inbox page
  - `5_inbox_with_emails.png` or `5_empty_inbox.png`: Inbox state
  - `6_email_content.png`: Opened email (if available)
  - `7_send_button.png`: Compose interface (if available)

## Development

To test without Docker:

```bash
pip3 install -r requirements.txt
python3 main.py
```

## Debugging

```bash
# Build image only
docker build -t test-tmail .

# Run with custom timeout
docker run --rm --env VERIFICATION_TIMEOUT=120 -v "$(pwd)/artifacts:/app/artifacts" test-tmail

# Interactive shell
docker run -it --entrypoint /bin/bash test-tmail
```

## Service Notes

⚠️ **Disposable Nature**: tmail addresses are:

- Temporary and short-lived
- Often blocked by services detecting disposable emails
- Not suitable for important registrations
- Perfect for one-time testing

## Common Use Cases

- Avoiding spam when testing signups
- Quick email verification testing
- Protecting primary email from unknown services
- Development and QA testing workflows
