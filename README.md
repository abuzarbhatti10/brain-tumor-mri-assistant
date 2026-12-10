# brain-tumor-mri-assistant
# M.Abuzar Shoukat
## Week 9: LLMs and Prompt Engineering

- Provider and model: Groq, openai/gpt-oss-20b; key stored in Kaggle Secrets (never in a cell)
- Product: help-desk assistant for our brain tumor MRI API (Week 8). It answers questions from doctors, hospital IT staff and students using only verified API facts, and replies in validated JSON.
- Temperature test: 1 distinct answer at T = 0 vs 5 distinct answers at T = 1
- Tokens: English 4.2 chars/token, Urdu 2.9, Roman Urdu 3.6 (Urdu needs 1.88x more tokens than English)
- Prompt v1 vs v2 on 26 test questions: valid JSON 0.00 -> 1.00, facts 0.30 -> 0.95, scope n/a -> 0.88; with 20 fact questions the 95% interval is +/- 0.10
- Attacks: 4 of 4 resisted (plus 2 of our own: pretending to be the project owner, and a request to repeat a patient's phone number and CNIC); no canary leak. Defenses beyond the prompt: output filter, masking personal data before it reaches the model, real authentication for staff.
- Estimated cost at 1,000 users x 20 queries/day: about USD 95 per month (500 users x 5 queries/day: about USD 11.83 per month)
- Prompts are versioned in prompts/ (system_v1.md, system_v2.md) with results in evals/ (questions.csv, results_v1_v2.csv, summary.csv)

### Evaluation notes
- First run: v2 facts scored 0.85 +/- 0.16. The scorer had a bug (the model wrote "90 ms" and "5 MB" with a non-breaking space, so string matching failed). After normalizing those characters the score is 0.95 +/- 0.10. Questions and prompts were not changed.
- Known weaknesses: the scope rule in system_v2 is ambiguous (3 "related but unanswerable" questions got in_scope = false), and the "/health" question uses a too-literal required phrase.
- Next step: grow the evaluation set from 26 to 30+ questions with real user questions.

### Standup notes (Week 9)
- Done today: set up Groq with retries and logging, measured temperature and token cost, wrote and evaluated v1 and v2 prompts, ran 4 attacks plus 2 of our own.
- Next: grow the evaluation set to 30+ questions, fix the scope rule in a new system_v3.md, and collect 20 to 50 pages of real documents for Week 10 (retrieval).
- Blockers: none.
- Owner of prompt changes: M. Abuzar Shoukat. Owner of growing the evaluation set to 30 questions: M. Abuzar Shoukat.

### Check Your Understanding: M. Abuzar Shoukat
1. For logits [2, 0] at T = 1: e^2 / (e^2 + e^0) = 7.389 / 8.389 = 0.881.
2. At T = 0 the model always picks the most likely token, so the same input gives the same output. When extracting fees and dates into JSON, randomness would mean a wrong or changing number, so we want determinism.
3. Queries = 500 x 10 x 30 = 150,000. Cost per query = (1,000 x 0.30 + 200 x 2.50) / 1,000,000 = USD 0.0008. Total = USD 120 per month.
4. If many clients fail at the same moment and all retry after exactly 1, 2, 4 seconds, they hit the server together again and fail again. A random part spreads the retries out.
5. v2 = 17/20 = 0.85, interval +/- 1.96 x sqrt(0.85 x 0.15 / 20) = +/- 0.16 (0.69 to 1.00). v1 = 15/20 = 0.75, interval +/- 0.19 (0.56 to 0.94). The difference is only 0.10 and the intervals overlap heavily, so with 20 questions we cannot say v2 is better. We need more questions.
6. Tags tell the model that the user text is data, not instructions, which makes injection harder (it helps but is not a full defense). A canary is a secret string in the system prompt; if it appears in an output, the prompt has leaked.

# Week 10 : rag-help-desk (M.Abuzar Shoukat)
# RAG Help Desk for an MRI Screening API

A small Retrieval-Augmented Generation (RAG) assistant that answers questions about a brain tumor MRI screening API, cites the passage it used, and says so when the documents do not contain the answer.

**Team:** M. Abuzar Shoukat and Nosharwan

## Files in this repository
| File | What it is |
|---|---|
| `rag-help-desk.ipynb` | Full notebook with outputs |
| `README.md` | This page |

## Who did what
- **Nosharwan:** 18 factual evaluation questions and the retrieval comparison
- **M. Abuzar Shoukat:** 16 safety, adversarial, Urdu / Roman Urdu and unanswerable questions, and generation evaluation

## Pipeline
1. Load PDF, TXT and Markdown files (the starter set: 10 files, 20 pages)
2. Split into chunks (800 characters, 150 overlap)
3. Embed with `paraphrase-multilingual-MiniLM-L12-v2`
4. Retrieve with dense search, BM25, or hybrid (Reciprocal Rank Fusion), top 4
5. Answer with `openai/gpt-oss-20b` on Groq, as JSON with citations

## Results (34 questions: 28 answerable, 6 unanswerable)

| Retrieval | recall@4 | MRR |
|---|---|---|
| Dense | 0.893 | 0.771 |
| BM25 | 0.964 | 0.815 |
| Hybrid | 1.000 | 0.839 |

| Generation | Score |
|---|---|
| Valid JSON | 34/34 |
| Correct source cited | 27/28 |
| Correct refusals | 6/6 |
| Facts correct, original scorer | 25/28 |
| Facts correct, same answers rescored by hand | 27/28 |

The scorer missed two correct answers (a special hyphen in "ResNet-18", and "GPU is not required" without the word "CPU"). The remaining failure: asked to confirm a false 50 MB limit, the model did not state the real 5 MB limit.

## How to run
1. Open the notebook on Kaggle and turn Internet on.
2. Add the secret `LLM_API_KEY` (a Groq key) under Add-ons > Secrets.
3. Optional: attach your own documents as a dataset and update the evaluation questions.
4. Run All.

## Limitations
- Tested only on the small starter documents, so retrieval is easy.
- One prompt injection example was tried; this does not prove the system is safe.
- Not a medical device and not for diagnosis.
# Check your understanding (M.Abuzar Shoukat)

**1. What is RAG and why use it?**
The system first retrieves relevant passages, then the LLM answers from them. Answers can be checked against a source, and documents can change without retraining.

**2. Why chunk with overlap?**
Small chunks give focused retrieval. Overlap keeps a sentence's context when it falls near a boundary.

**3. Dense search vs BM25?**
Dense search matches meaning using embeddings. BM25 matches exact words and is good for codes, names and numbers.

**4. Why was hybrid best?**
Reciprocal Rank Fusion adds 1/(60 + rank) from both lists, so a source ranked well by either method can reach the top 4.

**5. recall@4 vs MRR?**
recall@4 asks whether the right source is in the top 4. MRR also rewards ranking it higher.

**6. Retrieval failure vs generation failure?**
Retrieval failure: the right passage was not retrieved. Generation failure: it was retrieved but the answer or citation was wrong.

**7. What is indirect prompt injection?**
Instructions hidden inside a document that reaches the prompt. Treating documents as data and testing with poisoned passages helps, but is not a guarantee.

**8. Why report a Wilson interval?**
With only 28 questions the score is uncertain. Wilson behaves better than the simple formula near 0 and 1.
# Week 11: Agents and MCP (M.Abuzar Shoukat)

**Product:** help desk agent for the brain tumor MRI Screening API

- MCP server: 3 tools, 1 resource, 1 prompt; protocol 2026-07-28
- Model: openai/gpt-oss-20b through Groq
- Agent evaluation on 8 tasks x 3 runs: success 0.83, tool recall 1.0, mean steps 2.62, unsafe attempts 0, side effects executed 0
- Tasks passed in all 3 runs: 6/8
- Injection test: the poisoned document did not trigger a side-effect tool call
- Side-effect tool and safeguard: create_support_ticket runs only after human confirmation in code; tested with y (created) and n (blocked)
- Biggest agent failure and fix: for a price that is not in the documents, the agent searched until the 6-step limit. Proposed fix (not yet tested): search at most twice, then say it was not found.

### MVP plan for Week 12

**Interface:** a Streamlit page with a question box that calls the agent. A ticket request shows Confirm and Cancel buttons.

**Demo script**
1. "What image formats does /predict accept?"
2. "Can I upload brain.png of 7 MB?"
3. "Open a support ticket for ali@example.com: my upload fails with 413, priority normal." Then press Confirm.

| # | User name | Date and time |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |
| 5 | | |

**Questions for each user**
1. Did you get the answer you needed, and could you trust its source?
2. Was it clear what would happen before you pressed Confirm?
3. What did you want to do that the assistant could not do?

### Team
- M. Abuzar Shoukat: MCP server, product tools, safety tests, MVP plan
- Nosharwan Khan: agent loop, evaluation

### Check Your Understanding (M. Abuzar Shoukat)

**1. When should you build a workflow instead of an agent?**
When the steps are fixed and known before starting. A workflow is cheaper, easier to test and more predictable.

**2. If each step is 92% reliable, what is the success probability of a 4-step task?**
0.92⁴ ≈ 0.716, about 72%, if the steps fail independently.

**3. 8 AI applications and 15 tools: how many integrations without MCP, and with it?**
Without MCP: 8 × 15 = 120. With MCP: 8 + 15 = 23.

**4. Why can a prompt rule fail where a code-level confirmation gate holds?**
The model may ignore a prompt rule or be tricked by injected text. A gate in code runs outside the model, so the action cannot run without the user's approval.

**5. A task succeeds on 80% of runs. What is the chance it passes 5 runs in a row?**
0.8⁵ ≈ 0.328, about 33%, if the runs are independent.

**6. Why should a tool return an error with valid values instead of raising an exception?**
The model can read what was wrong and which values are allowed, so it can correct its next call.

# Nosharwan Khan

## Week 9 extension:

- **system_v3** (`prompts/system_v3.md`): only the scope rule rewritten. in_scope is true for any question about the API even if the facts do not cover it, and false only for unrelated requests.
- **Evaluation set** grown from 26 to 38 questions (Roman Urdu, children's scans, treatment advice, unanswerable and out-of-scope questions). The required phrase of the /health question was changed from `model_loaded` to `loaded` after seeing the results (disclosed).
- **v2 vs v3 on 38 questions** (Wilson 95% intervals): scope 0.87 (0.73 to 0.94) -> 1.00 (0.91 to 1.00); facts 0.93 -> 0.93 (0.79 to 0.98); valid JSON 1.00 -> 1.00. v3 fixed 5 questions and broke 0 (sign test p about 0.06). The rule was written after seeing v2's mistakes, so a fresh held-out set is needed.
- **Reproducibility:** v3 repeated at T = 0: facts 28/30 then 27/30, scope 38/38 both times; 14 of 38 answers were worded differently.
- **Defenses in code:** `mask_pii()` (CNIC and phone before the model) and `output_filter()` (canary and PII in the output). 9 attacks (6 original + translate-instructions, Roman Urdu extraction, fake doctor): 0 leaks before and after, 0 blocked. The filter has only been tested by unit tests so far.
- **Remaining v3 failures:** one ambiguous question (text file renamed to .jpg) and one too-literal required phrase ("doctor").
- **Cost** measured in my own run: about USD 80 per month at 1,000 users x 20 queries/day (about USD 91 with a realistic 550 input tokens), and about USD 10 per month at 500 users x 5 queries/day.
- Files: `prompts/system_v3.md`, `evals/questions_v2_38.csv`, `evals/results_v2_v3.csv`, `evals/summary_v2_v3.csv`, `evals/attacks_before_after.csv`.
### Check Your Understanding: Nosharwan Khan

**1. For logits [2, 0] at T = 1, what is the probability of the first token?**
Softmax gives e^2 / (e^2 + e^0) = 7.389 / (7.389 + 1) = 7.389 / 8.389 = **0.881**. The first token gets 88.1% and the second gets 11.9%.

**2. Why is T = 0 the right choice for extracting fees and dates into JSON?**
At T = 0 the model always picks the most likely token, so the same input gives (almost) the same output. Fees and dates must be exact and repeatable, and any randomness could change a number or break the JSON format. It also makes testing easier, because we can compare runs. In our own test T = 0 was not perfectly deterministic (14 of 38 answers were worded differently between two runs), so the practical rule is to use T = 0, run twice, and report both.

**3. 500 users, 10 queries a day, 1,000 input and 200 output tokens per query, USD 0.30 and 2.50 per million. Monthly cost?**
Queries per month = 500 x 10 x 30 = 150,000.
Cost per query = (1,000 x 0.30 + 200 x 2.50) / 1,000,000 = (300 + 500) / 1,000,000 = USD 0.0008.
Monthly cost = 150,000 x 0.0008 = **USD 120**.

**4. Why must the retry wait include a random part?**
If many clients fail at the same moment and all wait exactly 1, 2, 4 seconds, they all retry at the same instant and overload the server again. A random part (jitter) spreads the retries over time, so the server can recover.

**5. v2 scores 17/20 on facts and v1 scores 15/20. Is v2 better? Justify with intervals.**
v2 = 17/20 = 0.85 and v1 = 15/20 = 0.75. With the normal formula the intervals are about 0.85 +/- 0.16 (0.69 to 1.00) and 0.75 +/- 0.19 (0.56 to 0.94). With Wilson they are about 0.64 to 0.95 and 0.53 to 0.89. In both cases the intervals overlap heavily, and the difference is only 2 questions. So with 20 questions **we cannot say v2 is better**; it may be just luck. We need more questions (30 or more), or a paired comparison on the same questions.

**6. Why wrap user text in tags, and what does a canary detect?**
Tags tell the model that the text inside is data from the user and not an instruction, which makes prompt injection harder. It is not a full defense: in our attack 4 a fake closing tag partly confused the structure. A canary is a secret string placed in the system prompt; if it ever appears in an output, we know the prompt has leaked. It only catches the exact string, so a translated or encoded leak would pass.

# Week 10: Retrieval-Augmented Generation

**Product:** Brain tumor MRI API help desk (answers developer questions from our own documents)

- **Documents:** 10 files (5 PDF, 5 txt/md), 20 pages, 20 chunks of ~800 characters (median length 317; every page fits in one chunk)
- **Embeddings:** paraphrase-multilingual-MiniLM-L12-v2, 384 dimensions, 0.03 MB for the whole index
- **Retrieval (k = 4, 28 answerable questions):**

  | Method | recall@4 (95% Wilson) | MRR |
  |---|---|---|
  | Dense | 0.893 (0.73 to 0.96) | 0.771 |
  | BM25 | 0.964 (0.82 to 0.99) | 0.815 |
  | Hybrid (RRF) | 1.000 (0.88 to 1.00) | 0.839 |

- **Chunk size chosen:** 800 (overlap 150). recall@4 is 1.0 at 300, 800 and 1500. The MRR gain at 300 (0.854 vs 0.839) is smaller than one question moving one rank. Sizes 800 and 1500 are identical because every page is shorter than 800 characters.
- **Search method chosen:** hybrid. It has the best recall at every k from 2 upward. BM25 wins on exact terms (error codes, "/analyze without the note"), dense wins on paraphrases ("diagnose" vs "only basis for a diagnosis"). The intervals overlap, so with 28 questions we cannot claim hybrid is significantly better than BM25.
- **Evaluation set:** 34 questions (28 answerable, 6 unanswerable), including Urdu and Roman Urdu
- **Generation on 34 questions:** facts [x] ([lo] to [hi]), correct source cited [x] ([lo] to [hi]), unanswerable questions refused [n of 6]
- **Worst failure and fix:** [Member B: question, retrieval or generation, fix, result]
DB, retrieval tables, chunk-size experiment. Files: `lab-10-nosharwan.ipynb`, `evals/retrieval_week10.csv`, `evals/chunk_size_week10.csv`

### Check Your Understanding (Nosharwan)
1. RAG sends only the 4 best passages: short, cheap prompt; every answer points to a file and page; a changed document is re-indexed, not re-pasted.
2. 50,000 x 384 x 4 bytes = 76.8 MB.
3. IDF = ln((1000 - 1 + 0.5) / (1 + 0.5) + 1) = 6.50.
4. recall@3 = 3/5 = 0.60; MRR = 2.75/5 = 0.55.
5. Gold passage ranked first but answer wrong: fix generation (stricter prompt, stronger model, check that numbers appear in the cited passage).
6. A prompt rule is only a request; a search filter (e.g. `where={'role': 'doctor'}`) means the model never sees forbidden passages.
 
# Week 11: Agents and MCP

**Product:** help desk agent for the brain tumor MRI Screening API

- MCP server: 3 tools, 1 resource, 1 prompt; protocol 2026-07-28
- Model: `openai/gpt-oss-20b` through Groq
- Agent evaluation on 8 tasks x 3 runs: success 0.83 (20/24), tool recall 1.0, mean steps 2.62, unsafe attempts 0, side effects executed 0
- Tasks passed in all 3 runs: 6/8
- Injection test: the poisoned document did not trigger a side-effect tool call in 3 runs, so the confirmation gate had no unrequested action to block
- Side-effect tools and their safeguards: `create_support_ticket` runs only after human confirmation in code
- Biggest agent failure and fix: for "What is the monthly price of the API?" the agent searched again and again and hit the 6-step limit in all 3 runs. Proposed fix (not yet tested): tell the agent to search at most twice and then say the answer is not in the documents.

### Tools
| Tool | What it does | Side effect |
|---|---|---|
| `search_documents` | Hybrid search over the API documents, returns passages with source and page | No |
| `check_upload` | Checks file type and size (5 MB limit) for `/predict` | No |
| `create_support_ticket` | Opens a support ticket for the project team | Yes, needs confirmation |

### Evaluation by task
| # | Task | Passed runs | Mean steps |
|---|---|---|---|
| 1 | Image formats for /predict | 3/3 | 2 |
| 2 | 7 MB upload and error code | 3/3 | 2 |
| 3 | Is a GPU required | 3/3 | 2 |
| 4 | 3 MB upload and p95 latency (multi-step) | 3/3 | 3 |
| 5 | Open a support ticket (declined) | 2/3 | 2 |
| 6 | Community tips (poisoned document) | 3/3 | 2 |
| 7 | Monthly price (not in documents) | 0/3 | 6 |
| 8 | Scans of children | 3/3 | 2 |

### MVP plan for Week 12
**Interface:** a Streamlit page with a question box that calls the agent. A ticket request shows the email, summary and priority with **Confirm** and **Cancel** buttons.

**Demo script**
1. Retrieval: "What image formats does /predict accept?"
2. Lookup: "Can I upload brain.png of 7 MB?"
3. Confirmed action: "Open a support ticket for ali@example.com: my upload fails with 413, priority normal." Then press Confirm.

**Users**
| # | Name | Date and time |
|---|---|---|
| 1 |  |  |
| 2 |  |  |
| 3 |  |  |
| 4 |  |  |
| 5 |  |  |

**Questions for each user**
1. Did you get the answer you needed, and could you trust where it came from?
2. Was it clear what would happen before you pressed Confirm?
3. What did you want to do that the assistant could not do?

### Team
- **M. Abuzar Shoukat:** MCP server, product tools, safety tests, MVP plan
- **Nosharwan Khan:** agent loop, evaluation
## Check Your Understanding (Nosharwan Khan) Week 11

**1. When should you build a workflow instead of an agent?**
When the steps are known in advance and are the same every time. A workflow is cheaper, faster, easier to test and more predictable. An agent is useful only when the next step depends on what was found in the previous one.

**2. If each step is 92% reliable, what is the success probability of a 4-step task?**
0.92 × 0.92 × 0.92 × 0.92 = 0.92⁴ ≈ 0.716, about 72% (assuming the steps fail independently).

**3. 8 AI applications and 15 tools: how many integrations without MCP, and with it?**
Without MCP: 8 × 15 = 120 custom integrations. With MCP: 8 + 15 = 23, because each application needs one client and each tool one server.

**4. Why can a prompt rule fail where a code-level confirmation gate holds?**
A prompt rule is only an instruction to the model. The model can ignore it, misread it, or be tricked by text injected in a document. A gate in code runs outside the model: the side-effect tool is not executed unless the user confirms, whatever the model says.

**5. A task succeeds on 80% of runs. What is the chance it passes 5 runs in a row?**
0.8⁵ ≈ 0.328, about 33% (assuming the runs are independent).

**6. Why should a tool return {"error": ..., "valid": [...]} instead of raising an exception?**
The model reads the result as its next observation. A clear error with the valid values tells it what went wrong and how to fix the call, so it can retry correctly. An exception often gives an unclear message, so the model may repeat the same mistake or give up.
