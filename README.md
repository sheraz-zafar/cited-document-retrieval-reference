# Cited document retrieval reference

An independent software engineering reference for citation-first document retrieval. The local extractive pipeline uses fictional operations policies written for this repository. It has no client deployment, hosted service, model API, or third-party runtime dependencies.

## Reproduce locally

Use Node.js 20 or later. The release candidate was verified on Node.js 20.20.2. From the repository checkout, run:

```sh
npm ci --ignore-scripts --offline --no-audit
npm test
npm run evaluate
node ask.mjs "When do export download links expire?"
node ask.mjs "Do refund requests cover hotel bookings?"
```

The first question returns the verbatim 48-hour policy and citation `exports#1`. The second returns `insufficient_evidence`. The CLI also works directly with Node and needs no installation step.

## Architecture

```mermaid
flowchart LR
  corpus["Synthetic documents"] --> ingestion["Validate IDs and chunk paragraphs"]
  ingestion --> index["Build sparse TF-IDF embeddings"]
  question["Question"] --> retrieval["Embed query and rank by cosine similarity"]
  index --> retrieval
  retrieval --> decision["Check overlap, score and margin"]
  decision --> evidence["Return verbatim excerpt and stable citation"]
  decision --> refusal["Return insufficient evidence"]
```

## Design and trade-offs

Paragraph chunks retain source IDs and positions. Sparse TF-IDF vectors are reproducible and easy to diagnose, with weaker synonym and multilingual recall than neural embeddings. Exact cosine ranking is suitable for the fixture corpus. Larger deployments need a persistent versioned index, authorization before retrieval, and independent latency and quality measurements.

The answer generator is extractive. It emits a cited paragraph as data and abstains when similarity, margin or vocabulary coverage is weak. These heuristics can miss relevant paraphrases and can accept a lexically similar passage that does not answer the question. There is no cross-document synthesis, entailment model or guarantee that a source is true.

The reference has no instruction-following model or tool calls. Tests exercise user and document instructions at that boundary. Malicious passages can still be retrieved and displayed verbatim, so downstream consumers must escape displayed text and treat cited passages as untrusted. An LLM integration would require separate controls and adversarial evaluation.

The fixture evaluation reports top-1 retrieval hit rate, answer citation accuracy and abstention rate. Eight authored cases are a reproducibility check. They do not estimate real-world quality or production performance.

## Fixture results

| Check | Result |
|---|---:|
| Node test suite | 5/5 |
| Supported questions retrieved at rank 1 | 6/6 |
| Supported questions with the expected citation | 6/6 |
| Unsupported questions with expected abstention | 2/2 |

The corpus contains three fictional documents and six paragraphs. Document citations are stable within a version of the corpus. Inserting or reordering paragraphs can change their IDs. Both user and retrieved text remain data. The tests cover a fabricated-citation request and literal treatment of an instruction inside a retrieved passage.

## License

MIT. See [LICENSE](LICENSE). The synthetic fixture corpus is included under the same license.
