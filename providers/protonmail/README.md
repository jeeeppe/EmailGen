# ProtonMail Provider

Implementation for ProtonMail (https://proton.me) encrypted email service with advanced CAPTCHA handling.

## Overview

ProtonMail is a **personal encrypted email provider** offering:

- End-to-end encryption
- Zero-access encryption (provider cannot read emails)
- Free tier with basic features
- Strong privacy protection
- Complex CAPTCHA challenges for anti-bot protection

## Quick Start

```bash
# Copy and configure environment
cp .env.example .env
# Add CAPTCHA_API_KEY if you have one

# Run the provider
./run.sh
```

## Features

- [x] Automated account creation
- [x] Multi-method CAPTCHA handling
- [x] OCR with Tesseract (4 different configurations)
- [x] Third-party CAPTCHA API support
- [x] reCAPTCHA checkbox automation
- [x] Inbox access verification
- [x] Send capability testing
- [x] Comprehensive error handling
- [x] Screenshot documentation

## Implementation Details

### Account Creation Flow

1. Navigate to ProtonMail signup
2. Select free plan
3. Generate unique username/password
4. Handle CAPTCHA if present
5. Submit registration
6. Handle post-submission CAPTCHA
7. Check for verification requirements

### CAPTCHA Handling (Advanced)

The implementation includes sophisticated CAPTCHA solving:

#### 1. OCR with Tesseract

- Multiple PSM (Page Segmentation Mode) configurations
- Character whitelist for alphanumeric CAPTCHAs
- Automatic retry with different settings
- Image extraction and processing

#### 2. Third-Party CAPTCHA API

- Support for services like 2captcha/anti-captcha
- Base64 image encoding
- Configurable via CAPTCHA_API_KEY

#### 3. reCAPTCHA Automation

- Checkbox clicking for simple challenges
- Frame switching for embedded CAPTCHAs
- Screenshot capture for debugging

### Error Handling

The implementation handles:

- CAPTCHA failures (with multiple retry attempts)
- SMS verification requirements
- Email verification requirements
- Rate limiting
- Account creation blocks

## Environment Variables

See `.env.example` for configuration:

- `RUN_ID`: Unique identifier for this run
- `HEADLESS`: Run browser in headless mode (default: true)
- `CAPTCHA_API_KEY`: Optional third-party CAPTCHA solver API key
- `HTTP_PROXY`/`HTTPS_PROXY`: Optional proxy configuration

## Known Challenges

### CAPTCHA Complexity

- ProtonMail uses sophisticated CAPTCHAs
- May include image recognition challenges
- Rate limiting after failed attempts
- IP-based blocking for suspicious activity

### Verification Requirements

- May require SMS verification (blocks automation)
- May require external email verification
- Account creation limits per IP

## Artifacts

After running, check the `artifacts/` directory for:

- `result.json`: Standardized test results
- `credentials.txt`: Generated account details

- Screenshots:
  - `1_signup_page.png`: Initial signup page
  - `2_free_plan_selected.png`: Plan selection
  - `3_form_filled.png`: Completed registration form
  - `4_after_submit.png`: Post-submission state
  - `captcha_attempt_*.png`: CAPTCHA screenshots
  - `captcha_only_*.png`: Extracted CAPTCHA images
  - `5_inbox.png`: Inbox access (if successful)
  - `6_compose.png`: Compose window
  - `error_signup.png`: Error states

## Development

To test without Docker:

```bash
pip3 install -r requirements.txt
# Ensure Tesseract is installed: apt-get install tesseract-ocr
python3 main.py
```

## Debugging

```bash
# Build image only
docker build -t test-protonmail .

# Run with CAPTCHA API key
docker run --rm \
  --env CAPTCHA_API_KEY=your_key \
  --env HEADLESS=false \
  -v "$(pwd)/artifacts:/app/artifacts" \
  test-protonmail

# Interactive shell
docker run -it --entrypoint /bin/bash test-protonmail

# Test OCR locally
tesseract artifacts/captcha_only_1.png stdout
```

## CAPTCHA Solving Methods

### Method 1: Tesseract OCR

- **Success Rate**: ~30% for simple text CAPTCHAs
- **Configuration**: Multiple PSM modes tested
- **Best For**: Simple alphanumeric challenges

### Method 2: Third-Party API

- **Success Rate**: ~70-90% (service dependent)
- **Cost**: Varies by service
- **Best For**: Complex image CAPTCHAs

### Method 3: Manual Fallback

- **Success Rate**: 100%
- **Process**: Screenshot saved for manual solving
- **Best For**: Development and testing

## Security Notes

⚠️ **Important Considerations**:

- ProtonMail actively prevents automated signups
- Respect rate limits and Terms of Service
- Use for legitimate testing only
- Consider using ProtonMail's API for production use
- Account creation may be blocked from datacenter IPs

## Troubleshooting

### CAPTCHA Always Fails

- Try different proxy/residential IP
- Reduce automation speed
- Use headful mode for debugging
- Check if Tesseract is properly installed

### SMS Verification Required

- Cannot be automated without phone service
- Consider using different IP/location
- May indicate suspicious activity detection

### Account Creation Blocked

- IP may be blacklisted
- Too many attempts in short time
- Try again later or from different network

## License

This project is licensed under the MIT License - see the [LICENSE](../../LICENSE) file for details

## Acknowledgements

- [ProtonMail](https://proton.me) for their secure email service
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) for optical character recognition
- [Selenium](https://www.selenium.dev/) for browser automation
- [2captcha](https://2captcha.com/) and [anti-captcha](https://anti-captcha.com/) for CAPTCHA solving services
- [EmailGen](https://github.com/yourusername/EmailGen) for email generation and testing

## Disclaimer

'This implementation is for educational and testing purposes only. Ensure compliance with ProtonMail's Terms of Service and applicable laws when using this code.'

--- IGNORE ---
WQORDDTUJROKJVYUIHYI_1234567890_ABCDEFGHIJKLMNOPQRSTUVWXYZ_7964297564_UHJPRk1BTS5DT00_XYZYYHRYUPQZ
091234567890_ABCDEFGHIJKLMNOPQRSTUVWXYZ_7964297564_UHJPRk1BTS5DT00_XYZYYHRYUPQZ_6543210987
RTYUIOPASDFGHJKLZXCVBNM-4321098765_UHJPRk1BTS5DT00_XYZYYHRYUPQZ1234567890_ABCDEFGHIJKLMNOPQRSTUVWXYZ_7964297564
--- END IGNORE ---
