# EmailGen Requirements

## Overview

EmailGen aims to evaluate and automate the creation and basic operation of email accounts across multiple provider types using Debian 13 as the host environment. The project will:

- Programmatically create accounts ("generate emails and users") for selected providers.

- Validate that created accounts can receive verification emails and, where possible, send messages.
- Document challenges (e.g., sign-up friction, CAPTCHA, delays, spam filtering, API limits) and solutions/workarounds.
- Compare provider types (personal, disposable, less reliable) on reliability, ease of use, and security.
- Produce a detailed, well-structured report and a separate folder per provider with artifacts and findings.

## Goals and Success Criteria

- Account creation: For each target provider, can create a new account under realistic constraints and document the exact flow and inputs.

- Receive verification: For each provider, at least one external verification email (from a test sender/service) is received within a reasonable time window.

- Send capability:
  - Personal providers: Must support sending and demonstrate send/receive loopback tests.
  - Disposable/less reliable: Demonstrate receiving; attempt sending if the provider supports it.
- Proton Mail CAPTCHA challenge: Attempt to handle CAPTCHA and document the process and results (successful or not) with methods explored.
- Documentation quality: Per-provider folders with scripts (if any), logs, screenshots, and a consolidated report containing comparisons and recommendations.
- Constraints adhered: All work performed on Debian 13, including any local models or OCR.

## In Scope

- Providers
  - Personal: Proton Mail (<https://proton.me>), AtomicMail (<https://atomicmail.io>)

  - Disposable: tmail (<https://tmail.link>), Guerrilla Mail (<https://www.guerrillamail.com>)

  - Less reliable: Mailinator (<https://www.mailinator.com>)

- End-to-end sign-up flow automation/assisted automation where feasible (browser automation tooling permitted).

- Inbox validation (polling or UI scraping) to confirm receipt of verification emails.

- Optional sending tests where supported (SMTP/web UI), with rate/ToS compliance.

- Capturing and reporting issues: delays, spam folder behavior, rate limits, CAPTCHAs, phone/SMS verification requirements, IP blocking.

## Out of Scope

- Bulk/spam email creation or activity.
- Any action that violates provider Terms of Service or local law.
- Circumventing phone verification when it is mandatory without compliant methods.
- Long-term deliverability testing to many third-party domains (only minimal test sending is planned).

## Assumptions and Open Questions

- All automation and tools run on Debian 13.
  - Note: Running on Debian 13 inside Docker is acceptable as long as the container image is Debian 13-compatible and all tools/models run inside the container.
- Network access is available and not blocked by the providers.
- Some providers may require phone verification or paid plans; if so, outcomes will be documented and alternative providers/methods may be proposed.
- AtomicMail: Confirmed as https://atomicmail.io - a personal encrypted email provider similar to ProtonMail, offering end-to-end encryption, AI features, and no phone verification requirement.
- If additional personal-mail providers are desired (e.g., Tutanota/Outlook/Yahoo), they can be added by agreement.

## Stakeholders and Personas

- Researcher/Engineer: Implements automation, runs tests, and compiles findings.
- Consumer of findings: Chooses recommended provider(s) based on the report (reliability, ease, security, automation friction).

## High-Level Approach

- Use browser automation (e.g., Playwright or Selenium) on Debian 13 to perform sign-up, including CAPTCHA handling attempts.
- For disposables, utilize APIs when available; otherwise, automate UI.
- Implement provider-specific scripts/helpers to standardize flows and logs.
- Store artifacts (screenshots, HAR/network logs where safe, console logs) per provider.
- Generate a consolidated report comparing providers across agreed metrics.

## Execution Model and Packaging

- Each provider solution must be delivered as its own deployable script/module, runnable independently by a contestant from this repository.
- Containerization is acceptable and encouraged for reproducibility. Using Docker with a Debian 13-compatible base image is allowed (e.g., a Debian 13 tag when available). All dependencies, tools, OCR, and optional local models must be installed and executed within the container.
- For each provider, provide:
  - A Dockerfile that builds a Debian 13-compatible image with all required dependencies.
  - A simple entrypoint (e.g., `run.sh` or `python main.py`) to execute the flow end-to-end.
  - A minimal `README.md` with usage instructions, environment variables, and notes.
  - A `.env.example` file listing required configuration keys without secrets.
  - An `artifacts/` folder for logs, screenshots, and `result.json` outputs.

## Functional Requirements

1. Provider Onboarding Automation
   - FR-1.1: For each in-scope provider, implement a repeatable sign-up workflow (manual fallback allowed, but steps must be documented).
   - FR-1.2: Collect and store the following outputs per run: timestamps, chosen username/email, error messages, screenshots (key steps), and success/failure status.
   - FR-1.3: Detect and log friction points: CAPTCHA encountered, SMS requirement, payment prompts, IP/region restrictions.

2. Inbox Verification
   - FR-2.1: Send or trigger a verification email from a controlled test service to the new mailbox.
   - FR-2.2: Confirm the message appears in the inbox (or spam) within a defined timeout (default 10 minutes, configurable).
   - FR-2.3: Extract basic headers/metadata (From, Subject, Date) and store a minimal copy or summary for evidence.

3. Sending Test (where possible)
   - FR-3.1: For personal providers, send a test message to a test inbox and confirm receipt.
   - FR-3.2: For disposable/less reliable providers, attempt sending only if the provider supports sending; otherwise, record as not supported.

4. Proton Mail CAPTCHA Challenge
   - FR-4.1: Document baseline experience (manual) including rate/complexity of CAPTCHA.
   - FR-4.2: Attempt automation using: headless browser with scripted pointer/keyboard, OCR (e.g., Tesseract) on Debian 13, and where permissible, local AI models for recognition/description.
   - FR-4.3: If allowed and necessary, integrate a third-party CAPTCHA solving service; capture cost, latency, and success rate.
   - FR-4.4: Record outcomes, effectiveness, and ethical/ToS considerations for each method.

5. Reporting and Artifacts
   - FR-5.1: Produce a per-provider folder with: scripts (if created), README of steps, logs, screenshots, and a JSON summary of results.
   - FR-5.2: Produce a consolidated report comparing providers on reliability, ease of sign-up, time-to-first-receive, sending capability, and security observations.
   - FR-5.3: Provide clear recommendations prioritized by use case (personal vs. disposable needs).

## Non-Functional Requirements

- NFR-1: Platform: All scripts and tools must run on Debian 13. Running inside Docker with a Debian 13-compatible image is acceptable.
- NFR-2: Security/Privacy: Do not store real PII beyond what is necessary for test accounts; redact secrets in shared logs. Keep credentials in environment variables or an encrypted store.
- NFR-3: Compliance: Respect provider ToS and legal requirements. No scraping beyond necessary UI automation for owned sessions.
- NFR-4: Reproducibility: Provide clear setup instructions; pin tool versions where practical.
- NFR-4.1: Containerization: Each provider should include a Dockerfile and simple build/run commands to reproduce results on any host with Docker.
- NFR-5: Observability: Structured logs per step with timestamps. Screenshots at key checkpoints.
- NFR-6: Modularity: Provider flows implemented as separate modules/scripts with a common interface where practical.
- NFR-7: Performance/Time: Default inbox wait timeout 10 minutes; configurable per provider.

## Constraints

- OS: Debian 13 for all execution (including any OCR or AI models). Debian 13 inside Docker is acceptable.
- Network: Stable outbound internet required; VPN may be used when permitted and documented.
- Tools: Preference for widely available open-source tools (e.g., Python + Playwright/Selenium, Tesseract OCR). Any local models must run on Debian 13.
  - Container runtime: Docker (or a compatible OCI runtime) may be used to encapsulate dependencies and ensure Debian 13 environment parity.

## Data and Artifacts

- Per-provider JSON summary (example fields):
  - provider, type (personal/disposable/less reliable)
  - account_identifier (email/alias), created_at
  - encountered: captcha (bool/type), sms_required (bool), payment_required (bool)
  - signup_duration_sec
  - verification_received (bool), verification_latency_sec
  - sending_supported (bool), sending_test_success (bool), sending_latency_sec
  - errors (list), notes (string)
- Logs: Structured text logs with timestamps.
- Screenshots: Key steps (signup, inbox, sent message, error states).

## Deliverables

- Per-provider folders: `./providers/<provider>/` containing:
  - Dockerfile
  - `run.sh` (or `main.py` with a small `run.sh` wrapper)
  - `README.md` (usage, env vars, known issues)
  - `.env.example`
  - `artifacts/` (logs, screenshots)
  - `result.json`
- Consolidated report: `./report/EmailGen_Report.md` summarizing methods, results, comparisons, and recommendations.
- Top-level README explaining how to run scripts and interpret outputs (if scripts are produced).

## Directory Structure (proposed)

- `/providers/protonmail/`
  - `Dockerfile`
  - `run.sh`
  - `README.md`
  - `.env.example`
  - `artifacts/`
  - `result.json`
- `/providers/tmail/` (same structure as above)
- `/providers/guerrillamail/` (same)
- `/providers/mailinator/` (same)
- `/providers/atomicmail/` (same)
- `/report/EmailGen_Report.md`

## Acceptance Criteria

- AC-1: For each provider, either (a) account created and inbox verified via received message, or (b) a clear, reproducible reason for failure with evidence and proposed workaround.
- AC-2: For personal providers, demonstrate sending a test email successfully, with evidence.
- AC-3: Proton Mail CAPTCHA challenge: At least two distinct methods attempted (e.g., OCR + headless browser; third-party solver), with documented outcomes.
- AC-4: All activities executed on Debian 13; any local models/OCR run on the same host.
- AC-5: A consolidated report exists with comparative metrics and prioritized recommendations.
- AC-6: Provider folders contain logs, screenshots, and `result.json` with the defined fields.
- AC-7: Each provider can be built and run as a self-contained unit via simple commands (e.g., `docker build` + `docker run` or `./run.sh`) without global host dependencies beyond Docker.

## Risks and Mitigations

- R-1: Mandatory phone verification or paywalls block automation.
  - Mitigation: Document barrier; propose alternative providers or manual verification path.
- R-2: CAPTCHA complexity exceeds local capabilities.
  - Mitigation: Use third-party solver within ToS; document costs/latency; allow manual fallback.
- R-3: IP/region blocks.
  - Mitigation: VPN with provider-compliant regions; document configuration.
- R-4: Provider UI/API changes.
  - Mitigation: Keep selectors resilient; log changes; version scripts.
- R-5: Disposable providers remove send support.
  - Mitigation: Mark as not supported; focus on receive verification.

## Metrics for Comparison

- Time to create account (seconds)
- Time to first received email (seconds)
- Success rate of verification (percentage)
- Send capability and success rate
- Number/severity of friction points (CAPTCHA, SMS, payment, blocks)
- Security features observed (2FA availability, encryption claims)

## Reporting Outline

- Executive summary
- Methods and environment (Debian 13, tools used)
- Per-provider findings (setup, observed behavior, metrics, issues)
- Cross-provider comparison (tables/graphs)
- Recommendations by use case
- Proton Mail CAPTCHA challenge deep dive
- Limitations and future work
