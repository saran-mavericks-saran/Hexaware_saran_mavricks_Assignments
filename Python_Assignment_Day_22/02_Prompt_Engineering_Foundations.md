# Part 2: Prompt Engineering Foundations (Sets 1, 2, and 3)

---

## Set 1 – Weak Prompts – Developer Productivity

### Before / After Prompt Table
| Weak Prompt | Improved Prompt (Structured) | Explanation of Improvement |
|---|---|---|
| `Write code for login` | **Role:** Senior Python backend engineer.<br>**Context:** FastAPI service using PostgreSQL and bcrypt.<br>**Task:** Write a `/login` endpoint verifying email and password and returning a JWT.<br>**Constraints:** Use parameterised queries, never log passwords, return generic `401` on failure, max 60 lines.<br>**Expected Output:** Clean Python code block with type hints and brief usage note. | Replaces an ambiguous 4-word request with exact stack, security constraints, error-handling rules, and output format. |
| `Fix my SQL` | **Role:** SQL Server performance specialist.<br>**Context:** `Orders(order_id, customer_id, total)` joined with `OrderItems(item_id, order_id, sku)` returns duplicate `Orders` rows.<br>**Sample Data:** Order `1` has 2 items (`A`, `B`), producing 2 rows.<br>**Task:** Rewrite the query so each `order_id` appears once with `item_count`.<br>**Expected Result:** `order_id=1, total=50.00, item_count=2`. | Supplies schema, sample data, symptom (fan-out join), and exact expected output so the fix is deterministic. |
| `Explain this error` | **Role:** Python mentor.<br>**Context:** Junior developer encountering `TypeError: '>=' not supported between instances of 'MagicMock' and 'int'` in `pytest`.<br>**Task:** Explain why this happened and how to fix it.<br>**Audience & Format:** Beginner-friendly; 3 bullet points: (1) Root Cause, (2) Minimal Fix, (3) Prevention Tip. | Defines target audience and a concise 3-part format instead of an open-ended essay. |

### Zero-Shot vs Few-Shot Comparison (SQL Fix Prompt)
- **Zero-Shot**: Describes the schema and asks for a `GROUP BY` fix without examples. Output is usually accurate but may use an unexpected alias style (`COUNT(*)` vs `COUNT(oi.item_id)`).
- **Few-Shot**: Adds 1–2 example input/output pairs showing `COALESCE` and exact column naming (`item_count`). Output matches the team's exact SQL style and naming conventions on the first try.

### Three-Iteration Refinement (`Write code for login`)
1. **Iteration 1**: Added language & framework (`FastAPI + JWT`). *Change*: Eliminated Flask/Django guesswork.
2. **Iteration 2**: Added security constraints (`bcrypt`, generic `401`, no password logging). *Change*: Prevented common OWASP vulnerabilities (user enumeration, plaintext passwords).
3. **Iteration 3**: Added output contract (`type hints, <= 60 lines, no extra prose`). *Change*: Produced drop-in, review-ready code.

---

## Set 2 – Weak Prompts – Banking Operations

### 1–3. Original vs Improved Prompts
| Original | Improved Prompt |
|---|---|
| `Write an email to a customer about the failed payment` | **Role:** Banking Customer Operations Specialist.<br>**Context:** Recurring utility payment of \$120.00 failed due to insufficient funds on 23 Dec 2026.<br>**Tone:** Empathetic, professional, non-accusatory.<br>**Constraints:** Max 120 words; do not include full account numbers; include next-step CTA.<br>**Expected Output:** Subject line + 3-paragraph email body. |
| `Summarise this case` | **Task:** Summarise the attached support case note.<br>**Constraints:** Max 90 words; neutral factual tone; no customer PII.<br>**Expected Output Format:**<br>- **Issue:** (1 sentence)<br>- **Action Taken:** (1–2 sentences)<br>- **Next Step:** (1 sentence with owner) |
| `Make this better` | **Role:** Operations Communications Lead.<br>**Audience:** Senior VP of Banking Operations (executive summary).<br>**Rewrite Criteria:** Active voice, remove jargon, highlight SLA compliance %, max 60 words.<br>**Input:** `[SLA report paragraph]` |

### 4. Zero-Shot vs Few-Shot Comparison (`Summarise this case`)
- **Zero-Shot**: Produces the 3 headings (`Issue`, `Action Taken`, `Next Step`), but sentence lengths and phrasing vary between runs.
- **Few-Shot (2 examples)**: Providing two completed 3-bullet summaries locks in consistent tense (past tense for Action Taken, future/owner for Next Step) and exact length (~60 words).

### 5. Quality Checklist Applied to Best Prompt (`Failed Payment Email`)
- **Correctness**: Matches exact failure reason and amount without inventing fees.
- **Relevance**: Directly addresses customer concern and resolution path.
- **Completeness**: Includes subject, reason, next step, and support contact.
- **Safety**: Prohibits full account numbers/PII and avoids blaming language.

---

## Set 3 – Weak Prompts – Retail Support

### 1–3. Before / After Prompt Table
| Weak Prompt | Improved Prompt | Improvement Explanation |
|---|---|---|
| `Describe this product` | **Role:** Retail copywriter.<br>**Audience:** Busy home-office shoppers.<br>**Tone:** Warm, concise, practical.<br>**Task:** Write a **50-word** product description for an ergonomic wireless mouse.<br>**Prohibited Claims:** No medical/health cure claims, no unverified battery-life numbers.<br>**Expected Output:** Single 50-word paragraph. | Enforces word count, target buyer, brand tone, and compliance guardrails. |
| `Answer this customer` | **Role:** Retail Support Agent.<br>**Policy Context:** Orders delayed > 3 days qualify for a \$10 goodwill voucher; full refund if > 7 days.<br>**Customer Complaint:** Order #R-402 is 4 days late.<br>**Expected Structure:** (1) Apology, (2) Updated status, (3) \$10 voucher offer, (4) Closing. | Grounds response in actual store policy so the model neither over-promises nor under-compensates. |
| `Give me test cases` | **Task:** Generate test cases for `validate_coupon(code, cart_total)`.<br>**Rules:** `SAVE10` gives 10% off when `cart_total >= 50`; expired/unknown codes raise `ValueError`; max 1 coupon per order.<br>**Expected Output:** Markdown table with columns `ID | Type | code | cart_total | Expected Outcome`. | Supplies exact business rules and a structured table ready for QA sign-off. |

### 4. Few-Shot Prompt for Feedback Classification
```text
Classify each customer review as Positive, Neutral, or Negative. Return only the label.

Example 1:
Review: "Arrived two days early and works great!"
Label: Positive

Example 2:
Review: "Packaging was okay, product is average for the price."
Label: Neutral

Now classify:
Review: "Stopped working after one week and support never replied."
Label:
```

### 5. Three-Step Iterative Refinement (`Give me test cases`)
1. **Step 1 (Added function signature & rules)**: Prevented generic login/UI test cases unrelated to `validate_coupon`.
2. **Step 2 (Added boundary & exception rules)**: Ensured `cart_total = 49.99` vs `50.00` and invalid code `ValueError` paths were included.
3. **Step 3 (Specified Markdown table columns)**: Made the output immediately pasteable into QA tracking sheets.
