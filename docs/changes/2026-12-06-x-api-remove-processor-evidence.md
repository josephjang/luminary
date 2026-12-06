# Change Proposal: Remove the separate X processor evidence gate

## Summary

Remove the additional per-processor permission-evidence prerequisite for ordinary, authorized X API reading and summarization. Keep the API opt-in, spending limits, source scope, privacy and actual provider restrictions.

## Problem

The X reader's approved design added a private permission-evidence field and required a separate verification of the exact external model processor before each permitted read. The registration and feasibility trial already established the intended read-only, personal inference use. X's [AI agent resources](https://docs.x.com/tools/ai) and [MCP documentation](https://docs.x.com/tools/mcp) explicitly support AI tools fetching public posts, including app-only read-only connections and cloud agent clients. The separate condition can prevent ordinary use even when the user has approved the scope and spending and the actual processor does not train on the content.

The user requested removal of the extra gate after the correction recorded in `2026-12-06-x-api-processor-approval-overreach` and `2026-12-06-x-api-remove-processor-evidence` (feedback and run records). This serves P2, P8 and P14: limit mechanisms to recorded needs and distinguish the provider's actual requirements from an invented approval workflow.

## Requirements

- Remove the private `X API processing permission evidence` prerequisite, its template field, and active procedure references. Existing policies containing the old field remain compatible; it no longer controls dispatch.
- Ordinary public-content inference within the registered app purpose and authorized source scope does not require a separate processor approval record or request. Continue to prohibit model training and fine-tuning, unauthorized redistribution, access beyond the approved purpose, and violation of applicable provider terms. Stop if an actual restriction applies; do not bypass it through a different reader.
- Preserve the documented API opt-in, finite estimated allowance, credit checks, spending reservations, recovery, fixed read-only routes, secret protection, one-hop Article eligibility, image/quote/body completeness, separate summary identities and bookmark outcome safeguards. No code or new permission mechanism is needed.
- Preserve the prior proposal as historical evidence; this proposal supersedes only its separate processor-evidence prerequisite.

## Validation and observation

Verify the active shared procedure, runtime adapters and policy template no longer require a processor permission evidence entry, including fallback, spend-ledger and file-reader references. Check a normal opted-in, within-allowance read is not blocked by the absent legacy field, while absent or invalid opt-in/budget and an actual provider restriction still stop it. Verify Article and recovery bounds are unchanged. Run the existing offline tests and whitespace checks; do not call live services for this procedure-only change.

Expected effect: ordinary authorized X reading can proceed without a needless approval loop, while no out-of-scope, unbudgeted or incomplete-result success occurs. Observe the next ten eligible X attempts or 2026-12-19, whichever comes first, alongside the existing X reading observations. Record any actual restriction or unwanted disclosure separately.

### Implementation verification

The existing 65 offline tests passed. Twelve static assertions checked removal of the old field and prerequisite, continued approved-purpose and no-training restrictions, opt-in and budget controls, unchanged spending/recovery and Article contracts, unchanged helper and bookmark procedures, and template compatibility. The branch whitespace check passed. These are procedure and reader regression checks, not a live paid or model-service run.

## References

- [Original X API and Article proposal](2026-12-06-summary-x-api.md)
- [X Developer PPU Agreement](https://docs.x.com/developer-terms/ppu-agreement)
- [X Agent Resources](https://docs.x.com/tools/ai) and [MCP](https://docs.x.com/tools/mcp)
