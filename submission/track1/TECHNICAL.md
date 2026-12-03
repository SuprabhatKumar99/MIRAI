# MIRAI Track 1 technical notes

## Design

The standalone Python factory accepts the official Pallets Click repository and qualifies five task packages in Docker. It resolves the local release tag and HEAD to cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 and checks the proposed API signatures against a refreshed upstream main.

Live generation uses the Gemini Flash-Lite latest alias by default. The factory sends excerpts from five distinct modules of the pinned public Click source. The provider returns a proposed behavior, exact source replacements, three pytest cases and one deliberate defect in the proposed implementation. The factory checks the plan schema, unique source anchors, Python syntax and upstream novelty. A network-disabled Docker preflight tests the untouched baseline, the proposal and the mutation. It feeds candidate-specific failures back into a bounded retry. Harbor then verifies each accepted task with the full default pytest regression suite.

The bundled reference catalog records the original independently verified tasks. The reference mode needs no model key. A generated plan can be saved and replayed by the same factory using --plan. Replay reconstructs source patches from the original Git blobs and builds test inventories from the baseline results.

The task image checks out the same commit and installs Click in editable mode. It uses the pinned Python 3.13 Bookworm image, pytest 9.2.0, and Flit. Harbor 0.25.0 accepts the generated task schema version 1.4 and attaches the oracle patch and hidden tests at trial time. Neither directory is included in the Docker build context. The verifier checks the original test tree against the commit, runs the standard Click pytest suite and then the feature suite, and records a numeric reward. Any regression failure forces zero. Otherwise the reward is the number of passing feature cases divided by the number expected. The factory rejects Harbor trial errors and incomplete rewards.

## Task variation and mutation checks

| Task | Behavior | Mutant |
| --- | --- | --- |
| `delimited-param-type` | Split and convert one token into a typed tuple | Always splits on commas |
| `group-registration-order` | Keep registration order across help, completion, and merged command collections | Always sorts merged commands alphabetically |
| `inherited-parameter-source` | Resolve option provenance through enclosing command contexts | Stops the lookup at the active context |
| `echo-output-terminator` | Emit configurable text and binary separators | Drops the terminator when `nl=False` |
| `path-home-expansion` | Expand home-directory paths before filesystem validation | Expands string paths but leaves binary paths literal |

## Validation

The [validation summary](evidence/summary.json) records per-case outcomes and elapsed times. The [detailed logs](evidence/detailed-logs.zip) contain the build output, native test output, raw Harbor trial results, and mutation logs. The additional integrity run applies the reference patch and modifies an original test file. It gives reward 0.0 despite passing every feature and regression case. A source-only control also gives reward 0.0 with all three feature cases passing because disabling range clamping breaks seven existing tests.

The standard Click suite passed 2,434 tests. The optional upstream stress suite passed all 31,000 cases in a separate Docker run using pytest-xdist 3.8.0. The optional stress cases are outside the per-trial regression inventory.

The first path mutant disabled home expansion entirely and failed all three feature cases. A second mutant kept string expansion and broke only the binary path case, demonstrating partial credit. The original mutation log is also in the evidence bundle.

The initial image lacked `less`. The untouched Click suite recorded 24 pager failures. Adding the OS dependency resolved them without changing Click or its tests. The failed baseline log is included under `evidence/`.

## Live generation verification

Full live requests returned HTTP 503 during qualification attempts. The raw provider errors are under provider-attempts in the [detailed logs](evidence/detailed-logs.zip). A fixture supplied a known structured provider response and exercised the request schema, verbatim source anchors and the network-disabled Docker preflight. The fixture produced three feature failures on nop, three passes with the oracle and two passes with a partial mutant. The 81-second walkthrough and all five submitted sample tasks come from a complete reference run. The [timestamped stdout capture](evidence/recorded-terminal.ndjson) preserves the original timings and command output.

## Tools and findings

Python, Git, pytest, Docker, Docker Compose, Buildx, and Harbor run the factory and controls. OpenAI Codex assisted in implementing the pipeline and writing the reference catalog. Live task proposals use Gemini through its HTTP API. FFmpeg and Pillow render the timestamped terminal capture from actual factory stdout, with long waits shortened. The reference qualifications measure task behavior rather than comparative model performance.

The controls demonstrate three useful distinctions. The untouched commit cannot satisfy the new feature cases. Each reference patch satisfies its full contract while preserving the measured regression suite. Each deliberately incomplete patch earns partial credit. Test-tree integrity overrides feature success.
