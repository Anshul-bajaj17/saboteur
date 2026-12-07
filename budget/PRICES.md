# Prices used by the budget controller

Taken from https://platform.claude.com/docs/en/about-claude/pricing (fetched 2 December 2026), USD per
million tokens, list prices (no batch, no data-residency multiplier; requests are global).

| Model | Model id | Base input | 5m cache write | 1h cache write | Cache hit | Output |
|---|---|---|---|---|---|---|
| Claude Opus 5.5 | claude-opus-5-5 | 4.00 | 5.00 | 8.00 | 0.20 | 20.00 |
| Claude Sonnet 5.5 | claude-sonnet-5-5 | 2.00 | 2.50 | 4.00 | 0.10 | 10.00 |
| Claude Haiku 5.5 (prompt up to 100,000 tokens) | claude-haiku-5-5 | 0.10 | 0.125 | 0.20 | 0.01 | 0.50 |
| Claude Haiku 5.5 (prompt over 100,000 tokens) | claude-haiku-5-5 | 0.50 | 0.625 | 1.00 | 0.05 | 2.50 |

Reservation (addendum 3): before a request, its input tokens are counted (POST /v1/messages/count_tokens, which
is not billed) and the request is reserved at input tokens x the highest input rate the request could be billed
at (the 1h cache-write rate if it carries cache_control with ttl 1h, the 5m rate if it carries cache_control,
else the base rate; Haiku 5.5 at its over-100,000 rate when the count is above 100,000) plus max_tokens x the
output rate (thinking tokens are output tokens and are bounded by max_tokens). No server tools are used, so no
per-use charge can arise. The request is refused if the reservation exceeds what is left of the budget. After
the response, the reservation is replaced by the cost of the reported usage.
