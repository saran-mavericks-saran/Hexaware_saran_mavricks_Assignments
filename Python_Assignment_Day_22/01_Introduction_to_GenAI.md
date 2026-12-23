# Part 1: Introduction to Generative AI (Sets 1, 2, and 3)

---

## Set 1 – IT Service Desk Team

### 1. Activity Classification Table
| # | Activity | Classification | Justification |
|---|---|---|---|
| 1 | Summarising an incident ticket | **Suitable** | Condenses long ticket threads into structured summaries; easy for an engineer to verify against the original ticket. |
| 2 | Drafting release notes | **Suitable** | Converts commit/PR titles into user-friendly release notes quickly; reviewed before publishing. |
| 3 | Deciding who receives a production access grant | **Unsuitable** | Access control requires deterministic policy, RBAC/approval workflows, and human accountability. |
| 4 | Explaining an unfamiliar error message | **Suitable** | Helps engineers understand stack traces and common root causes faster, provided fixes are tested. |
| 5 | Approving a code change without review | **Unsuitable** | Bypasses accountability and security/correctness checks; AI can miss subtle logic or security flaws. |
| 6 | Generating test-case ideas | **Suitable** | Brainstorms edge cases and boundary inputs that QA engineers then validate and implement. |
| 7 | Pasting customer data to get a faster answer | **Unsuitable** | Violates data privacy/PII policies and risks leaking confidential customer information to external models. |
| 8 | Drafting user documentation | **Suitable** | Produces clean first drafts from feature specs that technical writers verify for accuracy. |

### 2. Three Suitable Use Cases (Benefit, Risk, Human Check)
1. **Summarising an incident ticket**: *Benefit* — Saves 5–10 minutes per handoff. *Risk* — May omit a critical timestamp or root-cause detail. *Human Check* — Shift engineer cross-checks severity, timeline, and affected service against ticket logs.
2. **Drafting release notes**: *Benefit* — Standardises tone and speeds up release prep. *Risk* — May overstate a fix or include internal jargon. *Human Check* — Product/release manager verifies every bullet against merged PRs.
3. **Generating test-case ideas**: *Benefit* — Expands coverage of boundary/negative scenarios. *Risk* — May suggest irrelevant or redundant cases. *Human Check* — QA engineer filters and maps cases to actual acceptance criteria.

### 3. Three Unsuitable Use Cases (Hallucination, Privacy, Accountability)
- **Pasting customer data (Privacy)**: Sending raw customer names, emails, or account IDs into an external GenAI prompt risks exposing PII outside approved security boundaries, violating GDPR/data-governance rules and potentially retaining sensitive data in third-party logs.
- **Approving a code change without review (Accountability)**: Code approval is a formal engineering sign-off. Delegating approval to an AI removes human ownership for production incidents, security vulnerabilities, and regulatory compliance.
- **Deciding production access grants (Hallucination & Accountability)**: GenAI lacks real-time authoritative IAM context and may hallucinate role justifications; access decisions must follow deterministic least-privilege rules and auditable manager sign-off.

### 4. Traditional AI vs Generative AI
- **Traditional AI** analyses inputs to **predict, classify, or score** based on patterns learned from labelled data (e.g., a logistic-regression or gradient-boosted fraud-detection model scoring a card transaction as `0.92` fraud probability).
- **Generative AI** learns probability distributions over tokens/pixels to **create new content**—text, code, images, or summaries—from a prompt (e.g., an LLM drafting a structured incident post-mortem from raw log notes).

---

## Set 2 – Banking Development Team

### 1. Activity Classification Table
| # | Activity | Classification | Justification |
|---|---|---|---|
| 1 | Explaining a legacy module | **Suitable** | Accelerates onboarding by summarising control flow; developer verifies against source. |
| 2 | Writing a regulatory interpretation | **Unsuitable** | Legal/compliance interpretation requires certified compliance officers; hallucination carries severe regulatory risk. |
| 3 | Generating unit-test scaffolding | **Suitable** | Eliminates boilerplate (`pytest` fixtures/mocks); developer writes/verifies assertions. |
| 4 | Sharing a production database dump for debugging | **Unsuitable** | Severe PII/PCI-DSS breach risk; production data must never leave secure environments. |
| 5 | Summarising a long design document | **Suitable** | Extracts key architecture decisions quickly for review. |
| 6 | Choosing an encryption standard without review | **Unsuitable** | Security architecture must follow vetted standards (e.g., AES-256-GCM, TLS 1.3) and InfoSec review. |
| 7 | Drafting a commit message | **Suitable** | Turns `git diff` into clear conventional commit messages; developer edits before committing. |
| 8 | Calculating interest rates for customers without verification | **Unsuitable** | LLMs are probabilistic and can miscalculate math; financial calculations must be deterministic code. |

### 2. Three Suitable Use Cases (Expected Output & Verification)
1. **Explaining a legacy module**: *Expected Output* — Plain-English summary of inputs, side effects, and dependencies. *Verification* — Trace key functions and unit tests in the IDE to confirm accuracy.
2. **Generating unit-test scaffolding**: *Expected Output* — `pytest` file with fixtures and parameterised skeletons. *Verification* — Run `pytest`, check assertions test real behaviour, and verify edge cases.
3. **Drafting a commit message**: *Expected Output* — `type: summary` + concise bullet points. *Verification* — Compare against `git diff --staged` before committing.

### 3. Three Unsuitable Use Cases (Potential Harm)
1. **Sharing a production DB dump**: Exposes customer PANs, balances, and PII, causing regulatory fines and reputational damage.
2. **Writing a regulatory interpretation**: Misinterpreting RBI/Basel/GDPR clauses can lead to non-compliant systems and audit failures.
3. **Calculating interest rates without verification**: Arithmetic errors directly overcharge or undercharge customers, creating financial liability.

### 4. Five Short Rules for Safe GenAI Use
1. **Never paste PII, secrets, API keys, or production data** into any GenAI prompt.
2. **Treat all AI-generated code and text as untrusted drafts**—review, test, and verify before use.
3. **Never delegate security, compliance, or financial calculations** to an LLM without deterministic verification.
4. **Use only company-approved GenAI tools** with enterprise data-protection agreements.
5. **Maintain human accountability**: the developer who commits or ships the output owns its correctness.

---

## Set 3 – Retail Technology Team

### 1. Activity Classification Table
| # | Activity | Classification | Justification |
|---|---|---|---|
| 1 | Generating SQL for a report | **Suitable** | Speeds up query writing when schema is provided; analyst verifies joins and totals. |
| 2 | Writing a promotional email draft | **Suitable** | Generates campaign copy variations quickly; marketing reviews claims and tone. |
| 3 | Setting product prices automatically with no review | **Unsuitable** | Pricing errors can cause massive margin loss or customer backlash. |
| 4 | Explaining a stack trace | **Suitable** | Speeds up debugging by highlighting likely causes. |
| 5 | Summarising customer feedback with names included in prompt | **Unsuitable** | Unnecessary PII exposure; names must be anonymised/redacted first. |
| 6 | Producing a first draft of API documentation | **Suitable** | Formats endpoint descriptions and examples from OpenAPI specs/code. |
| 7 | Generating a regex | **Suitable** | Produces regex patterns quickly; developer tests against positive/negative cases. |
| 8 | Confirming a library version from memory | **Unsuitable** | LLM training cutoffs cause outdated or hallucinated version numbers. |

### 2. Three Suitable Cases (Prompt & Verification Points)
1. **Generating SQL for a report**: *Prompt* — Supply table schemas, join keys, and desired columns. *Check* — Run `EXPLAIN`, verify `GROUP BY`/join cardinality (no duplicate rows), and spot-check totals.
2. **Generating a regex**: *Prompt* — Specify exact valid/invalid examples and flavour (Python `re`). *Check* — Run unit tests with valid, invalid, and ReDoS edge-case strings.
3. **Producing API documentation**: *Prompt* — Paste route signature and response schema. *Check* — Verify HTTP status codes, auth headers, and field types match actual code.

### 3. Three Unsuitable Cases (Failure Modes)
1. **Confirming a library version from memory (*Outdated information*)**: Model weights reflect a past training cutoff and cannot know today's latest stable or patched release.
2. **Setting product prices automatically (*Incomplete context*)**: The model lacks real-time supplier costs, competitor rules, margin floors, and regional tax constraints.
3. **Summarising feedback with customer names (*Privacy + Incorrect reasoning*)**: Leaks PII and may misattribute complaints across customers if threads are merged.

### 4. Why AI Output Is an Aid, Not a Source of Truth
LLMs predict plausible next tokens rather than querying a verified database or executing formal logic. Because they can hallucinate facts, miss live context, or make subtle reasoning errors, AI output must always serve as a **starting draft or productivity aid**—never an authoritative source of truth.
