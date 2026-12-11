# Policy engine

The default policy is conservative and deterministic. Missing or ambiguous source terms yield `UNKNOWN`; a verified non-commercial restriction yields `NC_BLOCKED`. Terms that permit commercial use can yield `CLEAR` or `CLEAR_WITH_ATTRIBUTION` only when provenance is complete and no additional review restriction remains. Gated access is reported separately and may set the overall verdict to `GATED`. A verdict is not a legal certification. See `policies/default.yaml`.
