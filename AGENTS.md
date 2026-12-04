# Development rules

This is an individual AI Engineering assignment (IC00BD87-3002) at the University of Oulu. Evaluate LiteratureExplorer with Ragas and black-box API tests.

- Work incrementally and explain implementation decisions. Prefer ordinary Python functions, clear English names, concise comments, and few dependencies.
- Ground test cases in real scientific papers. Never fabricate sources, references, responses, scores, or findings.
- Store private endpoints and credentials in a local `.env`. Keep `.env.example` limited to placeholders. Never hard-code or commit sensitive information.
- Keep target concurrency at two requests or fewer. Count every target attempt, including retries, against a total budget of at most 999 requests. Stop before dispatching an attempt that would exceed either limit.
- Use bounded, delayed retries for HTTP 429 and 502. Never stress test the target.
- Preserve raw target responses and cache target responses and judge outputs in ignored local storage. Keep credentials out of recorded request metadata.
- Validate the judge against human assessments. Record versions, run settings, and analysis inputs so results can be reproduced.
- During initialization, make no target or judge API calls and defer pipeline implementation. Do not commit or push during initialization.
