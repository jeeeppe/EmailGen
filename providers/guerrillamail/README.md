# Guerrilla Mail Provider

Implementation for Guerrilla Mail(https://www.guerrillamail.com) disposable email service.

## Overview

Guerrilla Mail is a **disposable email provider** that offers:

- Instant access without signup
- Auto-generated temporary email addresses
- 1-hour email retention
- Both send and receive capabilities
- Multiple domain options (guerrillamail.com, sharklasers.com, spam4.me)
- API access available
- Over 20 billion emails processed

## Quick Start

```bash
# Copy and configure environment (optional, works with defaults)
cp .env.example .env

# Run the provider
./run.sh
```

## Features

- [x] Instant email address generation (no signup)
- [x] Email address customization
- [x] Inbox monitoring with auto-refresh
- [x] Email sending capability testing
- [x] Screenshot capture at key steps
- [x] Email list extraction (sender, subject)
- [x] No CAPTCHA or verification required

## Implementation Details

### Email Address Generation

- Automatically generates a random email on page load
- Can be customized by editing the inbox ID
- Multiple domains available

### Inbox Monitoring

- Polls inbox for new emails
- Extracts sender and subject information
- Saves received emails to JSON file
- Auto-refresh capability

### Sending Capability

- Compose button available
- Full send functionality with To, Subject, Body fields
- Self-send test for verification

### No Account Management

- No signup or login required
- Email expires after 1 hour
- Old addresses remain accessible if you know them

## Environment Variables

See `.env.example` for configuration:

- `RUN_ID`: Unique identifier for this run
- `HEADLESS`: Run browser in headless mode (default: true)
- `VERIFICATION_TIMEOUT`: Seconds to wait for emails (default: 60)
- `HTTP_PROXY`/`HTTPS_PROXY`: Optional proxy configuration

## Known Characteristics

- **Instant Access**: No barriers to entry
- **Temporary Nature**: Emails deleted after 1 hour
- **Public Service**: Anyone can access if they know the address
- **No Authentication**: No password or verification
- **Rate Limiting**: May apply for excessive usage

## Artifacts

After running, check the `artifacts/` directory for:

- `result.json`: Standardized output with test results
- `email_address.txt`: Generated email address
- `received_emails.json`: List of received emails (if any)
- Screenshots:
  - `1_homepage.png`: Initial page load
  - `2_email_generated.png`: With generated address
  - `3_customized_email.png`: After customization (if done)
  - `4_inbox_with_emails.png` or `4_empty_inbox.png`: Inbox state
  - `5_compose_window.png`: Compose interface
  - `6_filled_compose.png`: Ready to send
  - `7_after_send.png`: Post-send state

## Development

To test without Docker:

```bash
pip3 install -r requirements.txt
python3 main.py
```

## Debugging

```bash
# Build image only
docker build -t test-guerrillamail .

# Run with custom timeout
docker run --rm --env VERIFICATION_TIMEOUT=120 -v "$(pwd)/artifacts:/app/artifacts" test-guerrillamail

# Interactive shell
docker run -it --entrypoint /bin/bash test-guerrillamail
```

## API Alternative

Guerrilla Mail also offers an API for programmatic access. This implementation uses browser automation for visual verification and testing of the web interface.

## License

This project is licensed under the MIT License. See the [LICENSE](../../LICENSE) file for details.

## Acknowledgements

### Contributors

- Developed by [Your Name](https://github.com/yourusername)
- Based on the structure of other disposable email providers in this repository.
- Thanks to Guerrilla Mail for providing a free disposable email service.
- Inspired by similar projects in the open-source community.
- Special thanks to contributors of related repositories for their insights and code examples.

### References

- [Guerrilla Mail API Documentation](https://www.guerrillamail.com/guerrillamail_api)
- [Playwright Documentation](https://playwright.dev/docs/intro)
- [Disposable Email Services Overview](https://en.wikipedia.org/wiki/Disposable_email_address)
- [Other Disposable Email Provider Implementations](../)README.md
- [GitHub Repository for This Project](https://github.com/yourusername/yourproject)
- [MIT License](https://opensource.org/licenses/MIT)
- [Docker Documentation](https://docs.docker.com/)
- [Python Official Site](https://www.python.org/)
- [Selenium Documentation](https://www.selenium.dev/documentation/)
- [Beautiful Soup Documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
