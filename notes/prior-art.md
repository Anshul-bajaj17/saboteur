# Saboteur: prior art

Written 2 December 2026 from research summaries checked against the sources
listed under each work. Every title, author, venue and number below comes from
those summaries; nothing was added from memory. Where a source could not be
read, or was read only in part, the entry says so. Where two sources disagree,
both values are given.

Corrected 7 December 2026 (two facts, marked "[corrected 7 Dec]" where they
stand): the planted defects number 106, not 104 (42 in Foresight at 509a5be
and 64 in Trimaran at a1a9bb2, each counted from its patches and its manifest;
the judging workflow gives the same two numbers,
runs/judging/gap-vs-planted.workflow.js),
and an AI defect cites a statement of the subject's own documents (its README,
or its DESIGN.md where it has one), not a QNX documentation page. The rest is
the planning note of 2 December as written.

The owner's rule applies throughout: Saboteur never claims that LLM mutation
testing is new. Its claim is limited to QNX-specific defect classes, running on
a QNX target, and a benchmark against hand-planted defects.

This file is planning material for the Saboteur repo. It is not input to the
defect generator and must not be put in any prompt.

Reading status at a glance:

| Work | Source read |
|---|---|
| LLMorpheus (arXiv 2024, IEEE TSE 2025) | Full text (arXiv v1 and v2); IEEE page unreadable |
| Mutahunter (GitHub tool) | Source code and git history, cloned 2 Dec 2026 |
| multiplex (ASE 2026) | Full published PDF; companion EASE 2026 paper not read |
| Test-aware mutant generation (ESEM 2026) | Full PDF |
| SWE-Mutation (Findings of ACL 2026) | Full text (arXiv HTML), repo README |
| ACH, mutation-guided test generation at Meta (FSE Companion 2025) | Full text (arXiv) |
| LLMs for mutation testing, comprehensive study (arXiv 2406.09843) | arXiv v4 and v5 |
| LLMs for multi-lingual equivalent mutant detection (arXiv 2607.00511) | arXiv paper |
| Scientific debugging for mutation testing (Mutation 2025) | arXiv paper |
| MOTIF, fuzzing-based mutation testing of CPS C/C++ (EMSE 2026) | About half of the arXiv HTML |
| CCmutator (ASE 2013) | **Not read.** Abstract and bibliographic record only |
| Mutation-based testing criteria for timeliness (COMPSAC 2004) | **Not read.** Abstract record only |

---

## 1. LLMorpheus: Mutation Testing using Large Language Models

- **Authors:** Frank Tip and Jonathan Bell (Northeastern University, Boston),
  Max Schäfer. Schäfer's affiliation is "GitHub, Oxford, UK" in arXiv v1 and
  "XBOW, Oxford, UK" in v2. Do not write "formerly GitHub Next"; the paper does
  not say it (the code repo does sit in the githubnext organisation).
- **Venue/year:** arXiv 2404.09952 (v1 15 Apr 2024, v2 7 Mar 2025). Journal
  version: IEEE Transactions on Software Engineering, 2025, pp. 1-21,
  DOI 10.1109/TSE.2025.3562025 (from Jonathan Bell's bibliography page and the
  NSF PAR author version marked accepted to TSE). The DOI resolves to IEEE
  Xplore document 10977824, which returned no readable content, so volume and
  issue are unverified.
- **Link:** https://arxiv.org/abs/2404.09952 (full text read at
  https://arxiv.org/html/2404.09952v2 and v1). Code:
  https://github.com/githubnext/llmorpheus (archived 3 Feb 2025; README points
  to https://github.com/neu-se/llmorpheus).

**What it does.** LLM mutation testing for JavaScript/TypeScript npm packages.
At a chosen location it replaces a code fragment with `PLACEHOLDER` and asks an
LLM for buggy replacements instead of applying fixed operators. The paper shows
these mutants resemble real bugs (wrong method, wrong argument, changed
condition) that StrykerJS's operators cannot produce.

**Pipeline.**
- *Generation:* Babel finds placeholder locations: conditions of `if`,
  `switch`, `while`, `do-while`; loop initialisers, updaters and headers; call
  receivers, arguments and argument lists. One prompt per location (Handlebars
  template). The system prompt casts the model as a mutation-testing expert. The
  user prompt holds up to 200 lines of surrounding code with the placeholder and
  the original fragment, suggests kinds of change, and asks for three
  replacements, each a one-line code block followed by "This would result in
  different behavior because ...". All prompts, completions and configuration
  are saved. A `--replay` mode is documented in the README, not the paper.
- *Building:* no compile step (JavaScript). Candidates are filtered: identical
  to the original, duplicate of an earlier mutant, or syntactically invalid
  (BabelJS parse). A mutant that does not match one AST node is widened to the
  enclosing node.
- *Running:* a modified StrykerJS (`--usePrecomputed`) runs the existing test
  suite on each mutant: killed, survived or timed out.
- *Equivalence:* manual. Two authors coded up to 50 survivors per project
  independently as equivalent, not equivalent or unknown, then reached
  consensus on all. For hard cases they wrote throwaway test code. "Unknown"
  covers changes whose effect on intended correctness could not be decided
  (e.g. `console.error` to `console.warn`).
- *Test writing:* none. Targeting LLM test generation at mutants is named as
  future work.

**Subjects.** 13 npm packages (from the 25 TestPilot subjects; 12 dropped because
StrykerJS failed, was too slow, or corrupted the file system). A case study on 4
Bugs.js bugs (Express.js #2, Hessian.js #4, Hexo #12, Karma #4; Figure 10's
caption says Hexo #2, the text says #12).

**Numbers** (checked against v2; default: codellama-34b-instruct, temperature 0):
- 9,967 candidates: 2,894 invalid (29.0%), 156 identical (1.6%), 205
  duplicates (2.1%). 6,712 mutants: 3,237 killed (48.2%), 3,155 survived
  (47.0%), 320 timed out (4.8%).
- StrykerJS: 4,969 mutants: 2,767 killed, 1,956 survived, 246 timed out.
- Manual equivalence: LLMorpheus 517 survivors, 403 not equivalent (78%), 105
  equivalent (20%), 9 unknown (2%). StrykerJS 430 survivors, 395 / 5 / 30
  (92% / 1% / 7%).
- Stability at temperature 0 (share of mutants seen in all 5 runs):
  codellama-34b 89.29-98.89%, codellama-13b 96.15-100%, mixtral-8x7b
  34.22-50%, llama-3.3-70b 28.26-58.94%. gpt-4o-mini is printed with the same
  range as llama-3.3-70b, possibly a copy error. Mutation score stayed
  relatively stable.
- Prompt ablation (mutants / survived): full 6,712 / 3,155; onemutation
  2,333 / 1,134; noexplanation 6,305 / 2,950; noinstructions 6,442 / 3,036;
  genericsystemprompt 6,629 / 3,064; basic 1,326 / 568.
- Cost (codellama-34b): 6,563,096 tokens, about USD 3.62 at octo.ai prices.
- Time: 23,890.64 s in total against 25,557.70 s for StrykerJS.
- Bugs.js: for each of the 4 bugs a mutant was either identical to the bug or
  caused the same test failures.

---

## 2. Mutahunter (codeintegrity-ai/mutahunter)

- **Authors:** the codeintegrity-ai GitHub organisation; `pyproject.toml`
  names Steven Jung as author and maintainer (121 of 126 commits on `main`).
  Licence AGPL-3.0.
- **Venue/year:** open-source tool, not a paper. Public release 21 Jun 2024
  (1.0.0); current version 1.3.2; last commit on `main` 17 Apr 2025 (97221a1).
  Not archived as of 2 Dec 2026.
- **Link:** https://github.com/codeintegrity-ai/mutahunter

**What it does.** A Python CLI (`mutahunter run --test-command ...
--source-path ...`, LiteLLM backend) that sends one line-numbered source file to
an LLM, gets single-line mutants back as YAML, applies each one, runs the user's
test command, and reports killed / survived / compile error / timeout counts, a
"Mutation Coverage" of killed / (killed + survived), and LLM cost. It maps
`.c` and ships tree-sitter queries for C, C++, C#, Go, Java, JS, TS, PHP,
Python, Ruby and Rust; the only example left is a Java/Maven toy. Host only.

**Pipeline** (version 1.3.2, read from the source; earlier features noted).
- *Generation:* one LLM call per file. The system prompt lists generic operator
  groups, including "Concurrency Issues" (race conditions, deadlocks, timeouts),
  resource failures, exception injection and "Security Vulnerabilities"
  (CVE-style buffer overflow, authentication bypass). Output is YAML (function,
  type, description, line, original, mutated). A per-function limit of 2 is
  passed to the template but the template never uses it. One retry on a YAML
  parse failure.
- *Building:* no real build. A tree-sitter parse error is counted as a
  "compile error". A genuine build failure only appears through the test
  command's exit code.
- *Running:* a dry run must pass first. Each mutant is copied over the file,
  the test command runs (30 s timeout), the file is restored. Verdict by exit
  code only: 0 survived, 1 killed, anything else raises. Timeouts become exit
  code 2 and are never counted. The error handler increments an attribute that
  is never initialised, so the first non-0/1 exit most likely aborts the run
  (read from the code, not run).
- *Equivalence:* none. Every survivor counts against the score. The pre-1.3
  README claimed "fewer equivalent mutants", citing arXiv 2406.09843, whose
  abstract reports the opposite (see work 7).
- *Test writing:* none in 1.3.x. From 1.1.5 (Jul 2024) to 1.2.2 an LLM wrote
  tests for surviving mutants: source, test file and survivors in; up to 5 YAML
  tests out, each tagged with a mutant id; a test was kept if it passed on the
  original and failed on the tagged mutant, otherwise logged as failed or weak.
  The command was commented out of the CLI in 1.2.3. The same LLM setup wrote
  both mutants and tests, and nothing checked that a test encodes intended
  behaviour. 1.2.0-1.2.4 also had an LLM-written markdown report on survivors.
  Diff-scoped mutation (1.1.0-1.2.4), coverage-report input, HTML report and a
  SQLite mutant DB existed in 2024 and were removed on 5 Mar 2025.

**Numbers.** No benchmark against planted or real faults, no equivalence rate,
no multi-project evaluation. README examples (Java BankAccount, gpt-4o-mini):
1.3.2 gives 7 mutants, 4 killed, 3 survived, 1 compile error (not in the 7),
57.14%, $0.00060, 29 s. The 1.2.4 README gives 30 mutants, 19 killed, 11
survived, 63.33%, $0.00167, 127 s. Its test-generation demo shows line coverage
47% to 100% and mutation coverage 92.86% to 92.86% (no gain). 305 stars, 27
forks on 2 Dec 2026.

---

## 3. multiplex: A Modular LLM-Based Mutation Framework

- **Authors:** Megan Maton (University of Sheffield), Gregory M. Kapfhammer
  (Allegheny College), Phil McMinn (University of Sheffield).
- **Venue/year:** ASE '26, 41st IEEE/ACM International Conference on Automated
  Software Engineering, Munich, 12-16 Oct 2026, ACM, pp. 3468-3472.
  DOI 10.1145/3832783.3834617. Tools and Datasets track per the README (not
  stated in the paper). No arXiv id found; do not cite one.
- **Link:** https://eprints.whiterose.ac.uk/id/eprint/246769/ (published PDF,
  CC BY 4.0, read in full). Code: https://github.com/LLM-Mutation/multiplex
  (MIT). Docs: https://multiplex.readthedocs.io/en/latest/. The Zenodo DOI in
  reference [11] and the demo video were not checked.

**What it does.** A Python framework for prototyping and comparing LLM mutant
generation techniques, with four swappable modules: method extraction
(TreeSitter), generation approach, LLM interface (LiteLLM, cloud or local),
and execution. Approaches: m-hazop (HAZOP guide words applied to a natural
language description of the method, then re-implemented), m-stpa (control
diagram, unsafe control actions, one mutant per action), m-unguided, and
re-implementations of LLMorpheus and Mutahunter (Mutahunter's prompts must be
supplied by the user for licensing reasons). Java and Python, one method at a
time. The paper calls Mutahunter "both language- and build-tool-agnostic".

**Pipeline.**
- *Generation:* one YAML config per run (language, file, method, runtool,
  approach, model, name of the environment variable holding the key). Each
  approach's controller prompts the LLM; intermediate outputs are kept.
- *Building:* TreeSitter syntax pre-screen; the execution module (Maven,
  Defects4J or pytest) inserts the mutant, builds, runs the tests, records
  compilable / survived / killed and the killing tests, then restores the file.
  Per-mutant test transcripts include the build-failure reason. No duplicate
  filter is described.
- *Equivalence:* the paper describes none. The code flags a mutant whose
  TreeSitter tree, ignoring comments and whitespace, is identical to the
  original. That is syntactic identity, not semantic equivalence.
- *Test writing:* none.

**Numbers.** Python study (10 PySnooper functions, gpt-oss:20B): 434 mutants,
215 competent; mutation scores 0.72 (m-hazop), 0.53 (m-stpa), 0.80
(m-unguided). The Java study (279 Defects4J bugs, Major as rule-based baseline)
is summarised from the companion paper without numbers. No cost or time
figures. Companion paper, not read: Maton, Kapfhammer, McMinn, "Empirically
Comparing Hazard-Guided LLM Mutation Techniques with Existing LLM- and
Rule-Based Approaches", EASE 2026, doi:10.1145/3816483.3816524.

---

## 4. Beyond Rule-Based Mutation Testing: Test-Aware Mutant Generation Using Large Language Models

- **Authors:** Nils Kiele, Zainab Saad, Zirui Wang, Steve Drew, Samira Ebrahimi
  Kahou (University of Calgary).
- **Venue/year:** ESEM 2026, LIPIcs vol. 394, 49:1-49:20, published 5 Oct 2026,
  DOI 10.4230/LIPIcs.ESEM.2026.49 (technical track per the PDF). arXiv
  2609.35841 v1, submitted 24 Sep 2026 (the PDF's 30 Sep date is the arXiv build
  stamp).
- **Link:** https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ESEM.2026.49
  (full PDF read); https://arxiv.org/abs/2609.35841. Code:
  https://github.com/codingWhale13/test-aware-mutants (no licence visible).
  Data: https://zenodo.org/records/20195774 (CC BY 4.0).

Note: one of our research summaries covered this paper from its abstract pages
only. The full-PDF summary supersedes it; where they differ, this entry follows
the full PDF.

**What it does.** One prompt gives the LLM the problem statement, the canonical
solution and the base tests, and asks for one subtle logical bug that keeps the
signature, compiles, passes every base test and fails on valid inputs. The
system prompt is adversarial ("exploit a semantic blind spot in the Base
Tests"). Compared with the same prompt without the tests (test-blind) and with
mutmut on default settings.

**Pipeline.**
- *Generation:* one mutant per (problem, model, prompt), temperature 0, no
  feedback in the main study. Two prompt families: AGENT1 (free-form reasoning:
  find a blind spot on valid inputs, plan a minimal change, dry-run it against
  the base tests) and AGENT2 (a fixed template). Constraints include: keep the
  signature, no full rewrite or obvious crash, no magic numbers or
  float-precision hacks.
- *Building:* Python; "Invalid" means does not compile or times out.
- *Equivalence:* the hidden EvalPlus extended tests act as oracle. Labels:
  Invalid, Rejected (killed by a base test), Success (survives base tests,
  caught by the oracle), Undetected (survives both). A manual review by one
  author (no inter-rater agreement) of 65 Undetected mutants used six classes:
  equivalent (cosmetic, semantic refactoring, out-of-spec fault, dead code) and
  non-equivalent (true oracle gap, ambiguous fault).
- *Test writing:* none. Figure 1 places "Create test case to fill the gap"
  outside the paper's scope.
- *Iterative ablation* (Gemini models only, up to 3 attempts): feedback
  depends on the failure; for Undetected it nudges the model away from
  equivalence, so the hidden oracle's verdict leaks into generation.

**Subjects.** Python only: EvalPlus HumanEval (164 problems, 7.7 base tests on
average) and MBPP (378, 3 base tests on average); self-contained single
functions. Five models (Gemini 3.1 Pro, Gemini 3 Flash, GPT 5.1 Codex Mini,
GPT 4.1 Mini, Qwen3-32B).

**Numbers.**
- Success rate, Gemini 3.1 Pro AGENT1 test-aware: 87.7% HumanEval (abstract;
  87.8%, 144/164, in the body) and 79.1% MBPP (299/378). Test-blind: 12.2% and
  23.0%. mutmut: 4.4% (126/2841) and 5.7% (195/3427).
- Weakest model, GPT 4.1 Mini: 5.5% to 31.7% (AGENT1).
- Manual review of 65 Undetected: 9 equivalent (13.8%), 49 true oracle gaps
  (75.4%), 7 ambiguous (10.8%).
- mutmut about 2.4 s per mutant; per verified mutant 54.0 s (HumanEval) and
  41.9 s (MBPP), against 36.6 s and 22.5 s for GPT 5.1 Codex Mini AGENT1
  test-aware.
- Iterative, Gemini 3.1 Pro HumanEval: 98.2% (AGENT1 test-aware), 99.4%
  (AGENT2 test-aware). These use oracle feedback.
- The text says median oracle kill rates are "roughly 10-30%"; Figure 5's
  medians do not match that range. Treat that sentence as loose.

---

## 5. SWE-Mutation: Can LLMs Generate Reliable Test Suites in Software Engineering?

- **Authors:** Yuxuan Sun, Yuze Zhao, Yufeng Wang, Yao Du, Zhiyuan Ma, Jinbo
  Wang, Mengdi Zhang, Kai Zhang, Zhenya Huang (University of Science and
  Technology of China, Beihang University, Peking University, NeoShell AI, an
  independent researcher).
- **Venue/year:** Findings of the Association for Computational Linguistics:
  ACL 2026, pp. 39651-39674 (Anthology 2026.findings-acl.1976). arXiv
  2605.22175 v1, 21 May 2026.
- **Link:** https://arxiv.org/abs/2605.22175 ;
  https://aclanthology.org/2026.findings-acl.1976/ ; code
  https://github.com/Sunny4Coding/SWE-Mutation (MIT).

**What it does.** A benchmark that scores LLM-written test suites by how many
mutated, still-wrong versions of a SWE-bench golden patch they catch. An LLM
agent writes the mutants to look like subtle human-written bugs. Two tasks for
the model under evaluation: test generation and test repair.

**Pipeline.**
- *Generation:* four modules, Locate -> Mutation -> Judge -> Self-Play, with
  Claude Sonnet 4 as default backbone. Locate confines mutation to files the
  golden patch changed, using a tree-sitter graph annotated with execution
  traces of the fail-to-pass (F2P) tests. Mutation chooses from 5 strategy
  groups with 18 sub-types, including "API specification/contract violations"
  and "stateful logic and sequence violations". The prompt asks for a "subtle,
  plausible, human-like bug", forbids `git reset`/`git clean`, and asks for
  JSON with `diff` and `explanation`.
- *Building:* the Judge requires the mutant to touch only allowed files, apply,
  pass syntax/compile checks, and fail at least one F2P test; failures go back
  to Mutation within retry limits. The repositories come with execution
  environments; neither paper nor README mentions Docker or the SWE-bench
  harness.
- *Equivalence:* no formal check. Non-equivalence to the F2P tests follows
  from the "fails at least one F2P test" gate. A manual study rated 100
  sampled mutants for compilability, realism and coupling.
- *Self-Play:* candidates are ranked by how many of 10 sampled LLM test suites
  they evade; the top 50% that evade more than 3 are kept.
- *Test writing:* the model under evaluation writes the suites; the benchmark
  measures them. It does not write tests for survivors of the existing suite
  (by construction every mutant is killed by an original F2P test).

**Subjects.** 500 Python instances from 11 repos (SWE-bench Verified) and 300
instances in C, C++, Java, TypeScript, JavaScript, Rust, Go, PHP and Ruby
(SWE-bench-Multilingual). Host only.

**Numbers.**
- 2,636 mutants from 800 instances (1,664 Python, 972 multilingual), per the
  paper. The repo README describes 800 instances and 3,934 mutation records;
  not reconciled.
- DeepSeek-V3.1, test generation under Mini-SWE-Agent: 10.20% verification,
  36.15% detection (the abstract's "even" example, not the best model). Best:
  Claude Sonnet 4.5, test repair under Claude Code, 59.20% VRR and 81.15% RDR.
- Mutation strategy comparison (abstract): 71.04% RDR against rule-based
  mutants vs 39.81% against agentic ones. Do not quote a few-shot average; the
  paper does not state one.
- Manual rating (100 mutants), compilable / realistic / coupled: rule-based
  100/38/39%, few-shot 84/72/59%, agentic 93/100/70%.
- Backbone swap (Claude-4 to DeepSeek-V3.1 or Qwen3-Coder) changes RDR by less
  than 1.5 points; Spearman 0.96 and 0.93.
- Statistics: 10,000-sample bootstrap CIs and Wilcoxon signed-rank tests.

---

## 6. Mutation-Guided LLM-based Test Generation at Meta (ACH)

- **Authors:** Christopher Foster, Abhishek Gulati, Mark Harman, Inna Harper,
  Ke Mao, Jillian Ritchey, Hervé Robert, Shubho Sengupta (Meta).
- **Venue/year:** FSE Companion '25 (industry track), Trondheim, 23-27 June
  2025, pp. 180-191. DOI 10.1145/3696630.3728544 per Crossref and UCL Discovery;
  the paper's own ACM reference block shows 10.1145/3663529.3663839, which looks
  like a template leftover. arXiv 2501.12862 v1, 22 Jan 2025.
- **Link:** https://arxiv.org/abs/2501.12862

**What it does.** ACH (Automated Compliance Hardening) starts from free text
about a concern (the evaluation used privacy concerns from earlier faults). An
LLM writes mutants for that concern and a second LLM writes unit tests that
catch them; engineers see the tests as code-review diffs. Kotlin/Android,
10,795 classes across 7 Meta platforms. The paper says results may be specific
to Kotlin, Android, Meta or simulated privacy faults.

**Pipeline.**
- *Generation:* a fault-generator agent writes mutants for the concern.
- *Building:* rule-based filter keeps mutants that build and pass the existing
  tests. Once one such mutant is found for a class, the workflow stops for that
  class.
- *Equivalence:* an LLM-as-judge equivalence agent.
- *Test writing:* a slightly modified TestGen-LLM writes tests that should pass
  on the original and fail on the mutant. Engineers review the tests.
- All three agents use Llama 3.1 70B, as separate agents.

**Numbers.** 31,677 mutants generated; 9,095 build and pass (29%); 4,660 judged
non-equivalent; 571 tests. Test-a-thons: 140 of 191 reviewed tests accepted
(73%); first trial 27 of 30 submitted (90%). About 36% judged possibly or
definitely privacy-related. 277 of 571 tests (49%) that add a kill add no line
coverage. Equivalence judge precision/recall: 0.97/0.44 with "unsure" not
counted, 0.79/0.47 with "unsure" as equivalent, 0.95/0.96 after stripping added
comments. Kill rate TestGen-LLM 2.4% vs ACH 15% ("likely actual"), 2.0% vs 12%
("believed"). The paper calls itself "the first to report the deployment of
LLM-based mutation testing at scale in industry".

Follow-up, reported in our summary: "Just-in-Time Catching Test Generation at
Meta", arXiv 2601.22832 v1 (30 Jan 2026), submitted to FSE 2026 industry track:
22,126 generated tests; 41 candidate catches reported, 8 confirmed true
positives, 4 serious. Our summary does not record whether the full paper was
read.

---

## 7. A Comprehensive Study on Large Language Models for Mutation Testing (LLMut)

- **Authors:** Bo Wang, Mingda Chen, Ming Deng, Youfang Lin, Mark Harman, Mike
  Papadakis, Jie M. Zhang.
- **Venue/year:** arXiv 2406.09843, five versions (v1 14 Jun 2024 to v5 22 Jan
  2026). The arXiv page lists no journal-ref, and the HTML shows a TOSEM
  template with placeholder volume. Kiele et al. (work 4) cite it as ACM TOSEM
  2026, doi 10.1145/3805038. Not confirmed on a publisher page. Earlier title
  "An Exploratory Study on Using Large Language Models for Mutation Testing"
  (not checked in this pass).
- **Link:** https://arxiv.org/abs/2406.09843

**What it does.** Empirical comparison of LLM mutant generation (7 LLMs;
BugFarm, LLMorpheus and the authors' prompt) against PIT, Major, LEAM and μBERT
on 851 real Java bugs (605 Defects4J 2.0, 246 ConDefects collected after the
models' training to limit leakage). Measures compilability, duplication,
equivalence, coupling and real-bug detection.

**Pipeline.**
- *Generation:* prompted LLMs, six few-shot examples from QuixBugs.
- *Building:* compilability measured automatically.
- *Equivalence:* manual on a sample (95% confidence, 10% margin; about 94-96
  per approach). Killed mutants removed first (860 of 1,437), then two authors
  checked the remaining 577 independently (Cohen's kappa 0.8).
- *Test writing:* none.

**Numbers. They change between versions; always cite the version.**
- v4 (Sep 2025), LLM vs rule-based: compilable 73.33% vs 99.90%; equivalent
  4.61% vs 1.10%; duplicates 10.14% vs 0.00%; real-bug detection 87.98% vs
  41.64%; coupling 49.41% vs 24.37%.
- v5 (Jan 2026, current): compilable 67.17% vs 99.90%; equivalent 4.74% vs
  1.10%; duplicates 9.38% vs 0.00%; real-bug detection 76.47% vs 41.64% (RQ1
  answer; 44.15% for rule-based in the abstract); coupling 51.54% vs 24.37%.
- The point differences read from the arXiv abstract while checking
  Mutahunter's README (+26.60 non-compilable, +10.14 duplicates, +3.51
  equivalent) match v4, not v5.
- Internal inconsistencies exist (PIT and Major coupling differ between Table 4
  and the RQ1 answer).

---

## 8. Large Language Models for Multi-Lingual Equivalent Mutant Detection: An Extended Empirical Study

- **Authors:** Honglin Shu, Zhao Tian, Dong Wang, Junji Yu, Jiazhe Zhang, Xuejie
  Cao, Junjie Chen, Yasutaka Kamei.
- **Venue/year:** arXiv 2607.00511 (v1 1 Jul 2026, v2 5 Nov 2026), no
  journal-ref. Extends Tian et al., "Large Language Models for Equivalent Mutant
  Detection: How Far Are We?", ISSTA 2024, arXiv 2408.01760.
- **Link:** https://arxiv.org/abs/2607.00511

**What it does.** Benchmarks LLM equivalent-mutant detection (zero- and
few-shot prompting, instruction fine-tuning, fine-tuned embeddings) against
compiler-based Trivial Compiler Equivalence (TCE: gcc and clang for C; javac
and Soot for Java), 7 ML classifiers and ASTNN, on MutantBench pairs: C, 1,088
pairs from 18 programs (mostly equivalent); Java, 3,302 pairs from 19 programs
(mostly non-equivalent).

**Pipeline.** Detection only, on labelled pairs. No generation, no building of
new mutants, no test writing.

**Numbers.** Best on C: fine-tuned CodeT5+, F1 91.57%. Best on Java: fine-tuned
UniXCoder, F1 86.58%. Zero-shot prompting on C: F1 18.12% to 30.14% (GPT-4
19.41%). Few-shot on C: 16.01% to 59.51%. The reported F1 in Table 3 is not
2PR/(P+R) of the reported P and R; check the averaging before quoting. TCE on C:
F1 10.08% under the "conservative" strategy; a "random" strategy reports
P 57.01 / R 62.07 / F1 47.17%, which is internally inconsistent. The C split
counts suggest "545" is a typo for 544.

---

## 9. Mutation Testing via Iterative Large Language Model-Driven Scientific Debugging

- **Authors:** Philipp Straubinger (CQSE GmbH), Marvin Kreis (University of
  Passau), Stephan Lukasczyk (JetBrains Research), Gordon Fraser (University of
  Passau).
- **Venue/year:** Mutation 2025 workshop at ICST 2025, Naples, presented 1 Apr
  2025. arXiv 2503.08182 v1, 11 Mar 2025. IEEE ICSTW 2025 pp. 358-367 comes from
  a search result and is not confirmed on a publisher page.
- **Link:** https://arxiv.org/abs/2503.08182

**What it does.** For each rule-based mutant, an LLM (gpt-4o-mini) runs a
hypothesis / experiment / conclusion loop, with every experiment run on both
the original and the mutant until outputs differ, then writes a test that must
pass on the original and fail on the mutant. The LLM may claim a mutant is
equivalent. Python, 10 projects; Pynguin as baseline.

**Pipeline.**
- *Generation:* not LLM; Cosmic Ray mutants (7,380 sampled from 15,992).
- *Building:* Python, no compile step described.
- *Equivalence:* the LLM may claim it; claims are checked by targeting flagged
  mutants, running all generated tests against them, and manual side-by-side
  review of a sample.
- *Test writing:* one killing test per mutant, up to 10 iterations.

**Numbers.** Single-prompt baseline: about 55% branch, 75% line, 60% mutation
score. Iterative and scientific variants together: about 80% branch, 90% line,
80% mutation score. Cost: under US$0.001 and about 5,000 tokens per mutant for
the baseline; about US$0.008 and over 70,000 tokens for Scientific 1-shot.
Equivalence claims: 2,427 flagged; 1,086 killed when targeted; 599 more killed
by the full generated test set; 742 left. A manual sample of 122 found 98
killable and 24 equivalent.

---

## 10. Fuzzing-based Mutation Testing of C/C++ Software in Cyber-Physical Systems (MOTIF)

- **Authors:** Jaekwon Lee, Fabrizio Pastore, Lionel Briand.
- **Venue/year:** Empirical Software Engineering 31(1), article 20, 2026,
  DOI 10.1007/s10664-025-10700-7 (per the University of Limerick repository
  record). arXiv 2503.24100 (v1 31 Mar 2025 to v3 3 Jul 2025). Reported to
  extend an ASE 2023 paper, "Fuzzing for CPS Mutation Testing" (arXiv
  2308.07949, not opened).
- **Link:** https://arxiv.org/abs/2503.24100
- **Reading status:** about half of the arXiv HTML. On-target execution is not
  described in the parts read; do not say it is absent.

**What it does.** Not LLM-based. Mutants from MASS; AFL++ finds inputs that
kill mutants the developers' suites miss; killing inputs become unit tests that
engineers must validate. Subjects: four C (nanosatellite utility library,
ASN1SCC-generated library, flight maths library, micro-satellite control
subset) and one C++ (ground software), several closed source.

**Pipeline.**
- *Generation:* MASS operators (sufficient and deletion sets).
- *Building:* best results with clang + AddressSanitizer + laf-intel.
- *Equivalence:* TCE removes equivalent and duplicate mutants (23.29-36.10% per
  subject). A "false positive driver" runs the original twice on each killing
  input and discards inputs whose outputs differ.
- *Test writing:* killing inputs become test drivers that call the original
  and assert the outputs seen during fuzzing. These pass by construction and
  may encode wrong behaviour, so engineers must check them. Five real faults
  were found this way.

**Numbers.** Kills 39.5-88.7% of the mutants the developer suites miss;
13.18-50.33 points better than SEMu (symbolic execution); combining with
symbolic execution adds under 1 point. Developer suites alone score
58.31-81.80%.

---

## 11. CCmutator: A mutation generator for concurrency constructs in multithreaded C/C++ applications

- **Source status: NOT READ.** Only the bibliographic record and abstract were
  available, plus a secondary operator table. No numbers are verified.
- **Authors:** Markus Kusano, Chao Wang (Virginia Tech).
- **Venue/year:** ASE 2013, pp. 722-725 (from a bibliographic record).
- **Link:** https://doi.org/10.1109/ASE.2013.6693142

**What it does (from the abstract).** Rule-based mutation of POSIX-thread and
C++11 concurrency constructs, built on Clang/LLVM; can mutate parts of a
program and generate higher-order mutants. Whether it mutates source or LLVM IR
is not verified.

**Pipeline.** Generation by Clang/LLVM-based operators. Building, equivalence
handling and test writing: not known from what was read; no test generation
is mentioned. Operators listed in ConPredictor (Yu, Wen, Han, Hayes, TSE,
DOI 10.1109/TSE.2018.2791521, Table 2) as taken from CCmutator: remove
lock/unlock, remove cond wait/timedwait, remove signal/broadcast, remove
join/yield, shift critical section, split critical section. This may not be
CCmutator's full set.

**Numbers.** None verified.

Earlier concurrency mutation work named in our summary, not read: ConMAn
(Bradbury, Cordy, Dingel; concurrent Java; the 2006 date is from secondary
sources) and Gligoric, Zhang, Pereira, Pokam, "Selective mutation testing for
concurrent code", ISSTA 2013, pp. 224-234 (bibliographic record).

---

## 12. Mutation-based testing criteria for timeliness

- **Source status: NOT READ.** Only the abstract record was available. No
  operators or results are verified.
- **Authors:** Robert Nilsson, Jeff Offutt, Sten F. Andler.
- **Venue/year:** COMPSAC 2004, Hong Kong, vol. 1, pp. 306-311 (SUNY record).
  DOI 10.1109/CMPSAC.2004.1342848 from search results only.
- **Link:** https://researchconnect.suny.edu/en/publications/mutation-based-testing-criteria-for-timeliness/

**What it does (from the abstract).** Proposes mutation-based test criteria for
timeliness in real-time systems, where response times depend on inputs,
execution times and task order, and shows how specification-based testing
applies.

**Pipeline.** Model and specification level, not source-level C, not LLM.
Building, equivalence and test writing are not known from what was read.
Follow-up named in search snippets only: Nilsson, Offutt, Mellin, "Test Case
Generation for Mutation-based Testing of Timeliness", ENTCS 164(4):97-114, 2006,
DOI 10.1016/j.entcs.2006.10.010. An earlier claim of a Linux/RTAI evaluation was
not found in any source and is dropped.

**Numbers.** None verified.

---

## Works cited by the sources above but not read

| Work | Where it was seen | What is known |
|---|---|---|
| MuTAP: Dakhel et al., "Effective Test Generation Using Pre-trained Large Language Models and Mutation Testing" | Cited by LLMorpheus and Mutahunter's README | arXiv 2308.16557 (title checked); Information and Software Technology 171, 2024, 107468 per LLMorpheus's reference. Generates mutants with a syntactic tool, then prompts an LLM for tests that detect them. |
| TestGen-LLM: "Automated Unit Test Improvement using Large Language Models at Meta" | Mutahunter's README; ACH builds on it | arXiv 2402.09171 (title checked). |
| MutGen: Guancheng Wang, Qinghua Xu, Lionel Briand, Kui Liu, "Mutation-Guided Unit Test Generation with a Large Language Model" | Cited by work 4 | arXiv 2506.02954; accepted in IEEE TSE. Language not stated on the abstract page. |
| AdverTest (Chang et al.) | Cited by work 4 | arXiv 2602.08146; adversarial mutant agent plus test agent on Defects4J, per work 4. Not opened. |
| EASE 2026 hazard-guided comparison (Maton et al.) | Reference [12] of work 3 | doi:10.1145/3816483.3816524. Not read. |

---

## What is not new

Each item below is present in at least one work above. Saboteur must not
describe any of them as new, first, or unique, and must not imply it by
omission (e.g. "unlike existing tools, Saboteur ...") unless the comparison is
specific and true.

1. **Using an LLM to generate mutants.** LLMorpheus (2024), Mutahunter (2024),
   LLMut (2024), multiplex, SWE-Mutation, ACH, test-aware generation.
2. **LLM mutants that resemble real bugs rule-based operators cannot
   produce, or are more coupled to real bugs.** LLMorpheus; LLMut (v4/v5);
   SWE-Mutation's realism and coupling ratings.
3. **Comparing LLM mutants against a rule-based tool on the same subjects.**
   LLMorpheus (StrykerJS), LLMut (PIT, Major, LEAM, μBERT), multiplex (Major),
   test-aware (mutmut), SWE-Mutation (cosmic-ray).
4. **Comparing guided LLM mutants against an unguided LLM baseline.**
   multiplex (m-unguided), test-aware (test-blind prompt), SWE-Mutation
   (few-shot).
5. **Domain- or concern-directed LLM mutants.** ACH (privacy concerns from
   free text); multiplex (HAZOP and STPA hazard analysis, including "untimely"
   and "too early" control actions).
6. **Safety-critical or real-time framing.** multiplex's STPA unsafe control
   actions; mutation testing of timeliness in real-time systems since at least
   2004 (work 12, abstract only); MOTIF on space and CPS C/C++.
7. **Concurrency, timeout, resource-failure and security mutation categories.**
   Mutahunter's prompt names race conditions, deadlocks, timeouts, resource
   failures, buffer overflows and authentication bypass, generically. Rule-based
   concurrency operators for C/C++ exist (CCmutator, 2013, abstract only) and for
   Java (ConMAn, not read). Do not say earlier tools "ignore concurrency or
   timing".
8. **API-contract and stateful-sequence violations as mutation categories.**
   SWE-Mutation's taxonomy has both.
9. **LLM mutation on C or C++.** Mutahunter maps `.c`; SWE-Mutation's
   multilingual subset includes C and C++.
10. **Mutation testing of embedded or safety-critical C/C++, with killing tests
    for survivors.** MOTIF (not LLM-based).
11. **Showing the LLM the existing tests and asking for a mutant that survives
    them.** Test-aware generation (2026); LLMut already had a prompt with unit
    tests. Neither that paper nor Saboteur has sole priority.
12. **Running the project's own test command against each mutant and
    reporting a score.** All mutation tools above.
13. **Filtering invalid, identical and duplicate candidates before running.**
    LLMorpheus, multiplex, SWE-Mutation's Judge.
14. **Recording prompts and completions, and replaying a run without the
    LLM.** LLMorpheus (paper: saved prompts; README: `--replay`).
15. **Manual equivalence review with two independent coders, an agreement
    statistic, and an "unknown" class.** LLMorpheus (consensus, "unknown"),
    LLMut (kappa 0.8), test-aware ("ambiguous").
16. **An LLM judging equivalence.** ACH (LLM-as-judge); work 8 for C and Java.
17. **Writing a test for each surviving mutant that passes on the original and
    fails on the mutant.** MuTAP (cited, not read), Mutahunter 1.1.5-1.2.2,
    ACH, scientific debugging (work 9), MOTIF.
18. **Iterative execution feedback to the generator or the test writer.**
    Test-aware ablation, SWE-Mutation Judge, scientific debugging, Mutahunter's
    weak/failed test loop.
19. **Separate agents for generation, equivalence and test writing.** ACH uses
    three separate agents. Saboteur's role split follows ACH and should be
    described as such.
20. **Human review that generated tests are worth keeping.** ACH's engineers
    reviewed tests; MOTIF says generated assertions encode observed behaviour
    and must be checked by engineers.
21. **Industrial deployment of LLM mutation-guided test generation.** ACH
    claims this.
22. **A modular or pluggable LLM mutation framework, multi-language, local and
    cloud LLMs.** multiplex.
23. **Low-cost LLM mutation and reporting cost.** LLMorpheus (about USD 3.62
    per full run), Mutahunter, test-aware (cost per verified fault).
24. **Checking whether LLM mutants reproduce known bugs.** LLMorpheus (4
    Bugs.js bugs), LLMut (851 real bugs).

---

## What Saboteur can claim, and how to word it

The owner's three claims, each with the evidence that none of the works read
does it. "Not found" means only that the sources listed above do not do it; it
is not a survey of the whole literature.

### Claim 1: QNX Neutrino-specific defect classes, each tied to a cited contract

Classes: message passing (MsgSend/MsgReceive/MsgReply), pulses, timers,
priorities, procmgr abilities, security policy, shared-memory handover,
deadlines. Each AI defect cites the statement of the subject's README or
DESIGN.md that it breaks (addendum point 2) [corrected 7 Dec].

- *Evidence of absence:* none of works 1-10 uses QNX or any RTOS as a subject.
  Subjects are JavaScript, Python, Java, Kotlin/Android, SWE-bench repositories,
  and space/CPS C/C++ (MOTIF). Mutahunter's concurrency and security categories
  are generic, not tied to an OS API. SWE-Mutation's "API contract violation"
  category is generic and its prompts ask for an explanation, not a cited
  document. LLMorpheus asks for a behaviour explanation, not a contract. CCmutator
  (not read) targets pthreads and C++11.
- *Strength:* "not found" in these sources. CCmutator and the timeliness work
  were not read, so we cannot say what their full operator sets cover.
- *Wording:* "Saboteur applies LLM mutation, an existing technique
  (LLMorpheus, Mutahunter, ACH and others), to QNX Neutrino C code, with defect
  classes specific to QNX message passing, pulses, timers, priorities, procmgr
  abilities, security policy and shared-memory handover. Each defect cites the
  QNX documentation page or project design statement it violates. We did not
  find earlier work with QNX-specific defect classes."
- Do not word the citation requirement as new in itself without the hedge:
  requiring a contract per defect was not seen in the prompts read, but
  contract-violation categories and explanation fields exist (SWE-Mutation,
  LLMorpheus).

### Claim 2: Building with the QNX toolchain and running on a QNX target under QEMU

- *Evidence of absence:* every tool read runs on the host: LLMorpheus
  (StrykerJS), Mutahunter (host test command), multiplex (Maven, Defects4J,
  pytest), test-aware (EvalPlus), SWE-Mutation (repository environments),
  scientific debugging (Python). For MOTIF, on-target execution is not
  described in the half that was read, so the claim against MOTIF is only "not
  found in the part we read".
- *Wording:* "Defects are cross-built with the QNX toolchain and the tests
  run on a QNX Neutrino target under QEMU, where the behaviour under test
  (IPC, pulses, timers, priorities, abilities) actually lives. The LLM mutation
  tools we read run on the host."
- Keep to the owner's rule: no QNX timings and no statements about how QNX's
  own software behaves. The claim is about where our tests run, not about QNX.

### Claim 3: A benchmark against 106 hand-planted defects hidden from the generator [corrected 7 Dec]

- *Evidence of absence:* the works read benchmark against real bugs (LLMorpheus,
  4 Bugs.js bugs; LLMut, 851 Java bugs; multiplex, Defects4J), against a hidden
  stronger test suite (test-aware, EvalPlus), against golden patches
  (SWE-Mutation), or against nothing (Mutahunter). None uses a set of
  hand-planted defects hidden from the generator (addendum point 1) to measure
  overlap and novelty of AI defects.
- *Strength:* "not found" in these sources. Hand-seeded faults as a test
  benchmark are a general idea in testing research; none of the sources read
  was checked for it, so claim this specific benchmark, not the idea of seeded
  faults.
- *Wording:* "We compare the AI defects against 106 hand-planted defects that
  the generator never saw, and count only confirmed gaps that no planted defect
  already represents."

### What else the sources show is absent, and how far to go

| Possible claim | What the sources show | Verdict |
|---|---|---|
| Per-defect contract citation judged by a separate reviewer | No work read requires a citation; ACH has separate agents but judges equivalence, not a contract | Describe as a design choice; at most "not found in the works we read". Do not call it new. |
| Five outcome classes (killed, survived-equivalent, survived-real-gap, unresolved, build failure) | LLMorpheus has "unknown"; test-aware has "ambiguous"; multiplex and Mutahunter record compile failures | Not new. Describe the classes without priority language. |
| Survivor-to-regression-test step | MuTAP, Mutahunter 1.1.5-1.2.2, ACH, scientific debugging, MOTIF | Not new. Say it builds on MuTAP- and ACH-style work. |
| Final reviewer checking that a test encodes intended behaviour, not just a difference | ACH engineers reviewed tests; MOTIF requires engineers to validate assertions; Mutahunter had no such check | Not new as an idea. Saboteur's version (checked against the cited contract) can be described, not claimed as first. |
| Separate roles (generator never judges or tests its own defects) | ACH uses separate agents; Mutahunter used one pipeline for both | Not new. Credit ACH. |
| Matched rule-based baseline with GO criterion 5c (AI gaps the baseline missed) | Rule-based comparisons are common (item 3 above) | Not new as a comparison. The specific result on QNX code is ours to report. |

Combinations are not a separate claim. Do not write "the first tool to combine
X, Y and Z"; that reads as a novelty claim built from parts that are each prior
art.

---

## Ideas to borrow

Generation
- **Placeholder prompting with several alternatives and an explanation each**
  (LLMorpheus). Asking for one replacement cut mutants from 6,712 to 2,333. Use
  the explanation field to carry the contract citation.
- **Structured output** with function, line, original, mutated, description
  (Mutahunter) or diff plus explanation (SWE-Mutation); add a `contract` field.
- **Prompt constraints** (test-aware): keep the signature; the defect must show
  on valid, in-contract inputs; minimal change; no magic numbers or timing
  hacks; a mental dry-run against each existing test. "Valid inputs" matches the
  citation rule.
- **Free-form reasoning over rigid templates**, especially for small models
  (test-aware: AGENT1 generally beat AGENT2).
- **STPA unsafe-control-action framing** for pulse, timer and deadline defects
  (multiplex: "inappropriate, missing or untimely", "Too Early"). The fuller
  list of STPA action types comes from the STPA literature, not from that paper.
- **Scope mutation to code the tests exercise**, using tree-sitter plus
  execution traces (SWE-Mutation), here for MsgSend/MsgReceive, pulse and timer
  paths.
- **Diff-scoped mutation** for cheap CI runs (Mutahunter 1.1.0-1.2.4).
- **Higher-order mutants** for realistic IPC defects (CCmutator, abstract only).
- **Keep the generator blind to verdicts.** The test-aware iterative ablation
  fed the oracle's "Undetected" verdict back to the generator. Saboteur's
  generator must get no feedback from the planted-defect comparison or the
  reviewers (addendum points 1 and 4).

Filtering and building
- **Require a passing dry run** of the original before any defect runs
  (Mutahunter).
- **Report invalid, identical and duplicate rates separately** before building
  (LLMorpheus); in C, "invalid" is a real build failure, Saboteur's
  build-failure class. Do not count a parse error as a compile error
  (Mutahunter's mistake).
- **Cheap TreeSitter pre-screens**: syntax check and syntactic identity
  ignoring comments and whitespace (multiplex). A first filter only.
- **Trivial Compiler Equivalence**: build original and defect with the same
  compiler (qcc for the target) and compare object code; identical objects mean
  provably equivalent (work 8, MOTIF).
- **Strip added comments before judging equivalence** (ACH: recall rose from
  0.44-0.47 to 0.96).
- **Count timeouts as their own outcome** and never let a non-0/1 exit abort the
  run (Mutahunter's 1.3.2 code shows both failure modes).

Judging survivors
- **Two independent reviewers, then consensus, with agreement reported**
  (LLMorpheus consensus; LLMut kappa 0.8). Test-aware used one reviewer and says
  so; do better.
- **Keep "unsure" separate**, not folded into "equivalent" (ACH Table 6;
  Saboteur's "unresolved").
- **Survivor taxonomy** (test-aware): equivalent as cosmetic, refactoring,
  out-of-spec, dead code; non-equivalent as true gap or ambiguous spec.
  "Out-of-spec" means no contract violation, so reject; "ambiguous" maps to
  unresolved.
- **Do not trust a bare LLM "equivalent" verdict.** Zero-shot F1 on C was
  18-30% (work 8); most LLM equivalence claims in work 9 were killable. Keep the
  test writer trying after the reviewer leans "equivalent"; a confirmed kill
  overrides it.
- **Measure the reviewer** on a labelled sample, e.g. the planted defects after
  the run (work 8).
- **Sample with a stated confidence and margin** when not every survivor can be
  reviewed (LLMut).
- **Write throwaway tests to decide hard cases** (LLMorpheus).

Test writing and checking
- **Run each experiment on both builds** until a difference appears, then turn
  it into a test (work 9). On a QNX target, an experiment can be a run under
  QEMU.
- **Double-run the original** to discard nondeterministic "kills" (MOTIF's false
  positive driver). This matters for timer, pulse and priority tests.
- **Feed failed and weak test attempts back to the test writer** (Mutahunter
  1.1.5-1.2.x), with the writer separate from the generator.
- **Check assertions against the specification, not observed output** (MOTIF's
  warning; Saboteur's final reviewer).
- **Control scheduling in timing tests** (priorities, CPU load, timer
  resolution) so a deadline defect fails reliably; mark the defect unresolved
  if the test is flaky (inference from work 12's framing, abstract only).
- **Report tests that kill without adding coverage** (ACH: 49%).
- **Report "believed" and "likely actual" kill rates separately** (ACH).

Reporting
- **Persist every prompt, completion and configuration, with a replay mode**
  (LLMorpheus), in the per-defect folder (addendum point 6). Run generation more
  than once and report overlap: stability at temperature 0 ranged from about
  28% to 100% by model (LLMorpheus).
- **One config file per run** (subject, model, prompts, name of the key's
  environment variable; multiplex).
- **Unguided LLM baseline as well as the rule-based one**, to tell whether QNX
  guidance helps (multiplex; test-aware's matched test-blind prompt).
- **Matched rule-based baseline in C**: MASS or another C tool at the same
  budget (MOTIF); CCmutator-style pthread operators for the synchronisation
  parts (abstract only).
- **Build-failure, duplicate and equivalent rates for both AI and baseline**
  (LLMut).
- **Small manual rating sample** (compilable / realistic / coupled), side by
  side for rule-based and AI defects (SWE-Mutation).
- **Bootstrap confidence intervals and paired tests** instead of bare
  percentages (SWE-Mutation).
- **Backbone swap** to check same-family bias between generator and reviewer
  (SWE-Mutation).
- **Cost and time per confirmed gap**, not per candidate (test-aware), alongside
  tokens, USD and wall time against the baseline (LLMorpheus).
- **Pin the version of every number cited** (LLMut's numbers changed between
  v4 and v5).
