# Step 5b: blind eval of the estimate pipeline on kintai_ja (Japanese, attendance SaaS)

Inputs: the answer key rubric, three customer emails, the AI traces in `out/estimate_steps/request_0*.txt/.json`.
This report has no answer values in it (no prices, totals, quantities, correct codes or rule text). Points are named by rubric number only.

"Trivial pass" means the AI got the point only because its quote was almost empty. For example, "does not apply the expired campaign" passes when nothing was applied at all.

## Scores

| Request | Score | Real passes | Trivial passes | What the final quote looked like |
|---|---|---|---|---|
| R1 (new customer, many items) | 3 / 20 | 1 (#12) | 2 (#5, #19) | 3 one-time lines only. The rules step broke, so the tax rate is 0 and the code marked the quote "NOT VALID". |
| R2 (small shop) | 3 / 17 | 0 | 3 (#6, #12, #13) | Empty quote (total 0). Only questions. |
| R3 (existing customer, add-on) | 4 / 20 | 1 (#13, weak) | 3 (#1, #10, #18) | 1 line, and its quantity is wrong. |
| **All** | **10 / 57** | **2** | **8** | |

All three quotes are unusable. Almost every point earned is a "did not do the wrong thing" check.

## Lost points and cause

### R1: 17 lost

- #1 NO_LINE: step 2.1 read the license table and the plan row was in the result, but it asked for the ID count. The count is in the email. Step 1 had left the quantity empty, even though the count was in its own "details" text.
- #2 BROKEN: the rules step was cut off ("told to submit now", junk output). Before that, it never opened the volume-discount side table on the license sheet.
- #3 NO_LINE: no plan line (same cause as #1).
- #4 NO_LINE: the option row was in the tool result at step 2.2. The AI asked for the quantity and suggested a subset of staff.
- #5: trivial pass.
- #6 NO_LINE: the payroll option row was in the result at step 2.3. The AI asked for "the exact code", although the code was in the same row.
- #7 NO_LINE: there are no monthly lines at all.
- #8 BROKEN: the setup-fee row was in the rules step's tool result, but the step gave no usable answer.
- #9 BROKEN: no step ever opened the campaign file.
- #10 NO_LINE: the right reader row, with its "no PC needed" text, was in the result at step 2.4. The AI asked which model to use.
- #11 NO_LINE: the tablet row was in the result at step 2.5. The AI asked instead. Step 1 had also named this item badly: it called a tablet an "IC card device".
- #12: pass (installation line correct).
- #13 BROKEN: shipping is a rules-step item. The hardware note block was never read.
- #14 BROKEN: both migration lines are present, but the limit note (seen at step 2.7) never reached the conditions, because the rules step gave no answer.
- #15 NO_LINE: the training row was in the result at step 2.8. The AI asked because the email used a different word for the same service.
- #16 BROKEN: step 1 captured the customer's own-card remark, but nothing reached the conditions or the questions.
- #17 BROKEN: one-time lines are missing, and the tax is 0 because the rules step returned no tax cell.
- #18 BROKEN: there is no monthly part and no first-year total.
- #19: trivial pass.
- #20 BROKEN: none of the key questions were asked. The questions from step 2 are about codes and models that were already in its own tool results.

### R2: 14 lost

- #1, #2, #3, #4 NEEDS: step 1 listed only the tablets. It missed the plan/license item, which the customer asks for indirectly ("cheapest plan", "how much per month"). With no plan item, nothing downstream could price it.
- #5 RULES: the rules step read the setup-fee row but added no setup line. It also never opened the campaign file, even though it asked "is any campaign applicable?".
- #6: trivial pass.
- #7 NO_LINE: the right tablet row was in the result at step 2.1. The AI asked which size to use, and offered a hidden, discontinued row as the other choice.
- #8 RULES: the hardware note block (shipping) was never read.
- #9 NO_LINE: there are no one-time lines (mainly because of #7).
- #10 NEEDS: there is no monthly part, because the plan was never listed.
- #11 NOT_FOUND: the rental side table on the hardware sheet was never read in this request.
- #12, #13: trivial passes.
- #14 RULES: the contract-term rule was in the rules step's tool result (two places), but the conditions are empty.
- #15 RULES: the lead-time rule was in the rules step's tool result, but the conditions are empty.
- #16 NEEDS: the headcount question was never raised, because licenses were not an item.
- #17 NOT_FOUND: buy-vs-rent could not be asked because the rental table was never seen. The Wi-Fi remark was also not raised.

### R3: 16 lost

- #1: trivial pass.
- #2 RULES: the site-setup row was in the rules step's tool result twice, but no extra line was added.
- #3 NO_LINE: the reader row was in the result at step 2.2. Its type word matches the email. The AI asked which model the HQ uses. The past quote and the customer-contract list, which say this, were never opened.
- #4 NOT_FOUND: step 2.3 searched only the main price file. It never opened the hardware file, where the card row is.
- #5 RULES: the hardware note block (shipping) was never read.
- #6 NO_LINE: the training row was in the result at step 2.6. The AI asked anyway, and offered the hidden old-price sheet as a "second" option.
- #7 NO_LINE: there are no one-time lines.
- #8 RULES: the volume side table was never opened, and the existing ID count from the email was never combined with the added IDs.
- #9 NO_LINE: the plan row was in the result at step 2.1. The AI asked "what is the unit?".
- #10: trivial pass.
- #11 RULES: the AI quoted only the subset the customer named. The note that says how per-ID options must be counted was read by the rules step (its step 3) and by step 2.5, but no fix was made.
- #12 NO_LINE: the row and the counting note were both in the result at step 2.5. The AI asked for the quantity.
- #13: pass (the one line has no wrong discount).
- #14 RULES: the rules step did not read the support table and did not recompute support. The customer's current support plan is in the email.
- #15 NO_LINE: the plan and option lines are missing.
- #16 NO_LINE: the tax rule itself is fine, but it is applied to an almost empty quote.
- #17 NEEDS: step 1 put the Pro-vs-Standard comparison under "unclear" instead of making it an item or alternative, so it was never computed.
- #18: trivial pass.
- #19 RULES: the add-ID term rule was in the rules step's tool result, but the conditions are empty.
- #20 RULES: the rules step returned no questions. The step 2 questions are about things already in the files.

## Cause counts (47 lost points)

| Cause | R1 | R2 | R3 | Total |
|---|---|---|---|---|
| NO_LINE | 8 | 2 | 7 | **17** |
| RULES | 0 | 4 | 7 | **11** |
| BROKEN | 9 | 0 | 0 | **9** |
| NEEDS | 0 | 6 | 1 | **7** |
| NOT_FOUND | 0 | 2 | 1 | **3** |
| WRONG_ROW | 0 | 0 | 0 | 0 |
| TAX | 0 | 0 | 0 | 0 |

## Main patterns

1. **Step 2 asks instead of answering (NO_LINE, 17).** There were 15 price searches. 12 returned no line, and in 11 of those the right row was on screen. The AI still returned no line and asked something already answered by the email or the same row ("which code?", "what unit?", "which model?"). It never picked a wrong or outdated row (WRONG_ROW = 0). Reading the tables is not the problem; committing to a line is.
2. **The rules step reads but does not act (RULES, 11).** In R2 and R3 it read the fee rows, terms, lead time and option-coverage note. It then submitted empty extra lines, adjustments and conditions. In R1 it ran out of budget and produced junk (BROKEN).
3. **Some places are never visited.** No step in any request opened the campaign file or the past quote / customer list. No step read the hardware note block. The volume-discount side table was never read. The rental side table was read once (R1), but not in R2, where it mattered.
4. **Step 1 misses implied items.** It missed the plan when it was only implied (R2), left a stated quantity empty (R1), and put a requested comparison under "unclear" (R3).
5. **The code cannot express this quote type.** The quote is one list with one subtotal. It has no one-time vs monthly split, no tax per category and no first-year total. Even with every line correct, the subtotal, tax and first-year checks (R1 #7/#17/#18, R2 #4/#9/#10) would still fail. I did not count this as a cause, because upstream causes came first.

## Domain / Japanese finding

**Mostly general method weaknesses, not Japanese-specific.**

- The tools read the Japanese files correctly. Japanese headers (including multi-line and merged ones), notes, strike-through marks and hidden flags all came through clean. There was no mis-read value and no WRONG_ROW.
- The biggest causes (NO_LINE, RULES, BROKEN) are the same over-asking and do-nothing behaviour on exact matches. For example, the payroll option name in the row is identical to the email wording, and the AI still asked. Language does not explain that.
- **Small language-related signals:**
  - The `find` tool failed on a Japanese query with a space in it (Japanese has no word spaces). The AI recovered on the next search.
  - Two refusals came from Japanese synonyms ("説明会/操作説明" vs "研修"). The model may handle Japanese paraphrase less well. But the same model also refused exact matches, so this is at most a minor factor.
  - Twice the AI treated items marked hidden and outdated/discontinued (marked in Japanese) as valid "other options" and asked about them. Either the model did not take the Japanese status words seriously, or it ignored the hidden flag. I cannot tell which from these traces.
  - Questions came out in English inside a Japanese quote. This is cosmetic.
- **Tool weakness (general, but this file layout exposed it):** `list_blocks` shows no title or column names for side tables whose title row sits above the header. The volume-discount table and the rental table were listed only as row counts, so the model had no reason to open them. This is about layout, not about the language.
- **Domain-shape weakness:** this domain needs a two-part quote (one-time + monthly + first-year). It also has rules that change quantities (options counted over all IDs, tiers set by the total after an add-on) and an existing-customer context kept in another file. The current method has no place for the first, and step 3 did not act on the second even when it read it. These are method gaps that this domain shows clearly. They are not language problems.
