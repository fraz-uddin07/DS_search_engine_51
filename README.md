# Distributed Search Engine: introductory prototype

A small local search service for exploring the first building blocks of the
project: WikiText loading, text preprocessing, a custom SQLite inverted index,
BM25 ranking, and a gRPC interface. It is intentionally a single-process,
single-index prototype.

## What is included

- A local WikiText raw-file loader that treats each non-empty line as a document
  and strips simple section-heading markers.
- Lowercase Unicode word tokenization.
- A custom inverted index stored in SQLite (`documents` and `postings` tables).
- BM25 search with fixed introductory parameters (`k1=1.5`, `b=0.75`).
- gRPC methods for indexing documents and searching.
- A Docker smoke test that loads a tiny WikiText-shaped fixture, indexes it,
  and checks a known search result.

## Run the Docker smoke test

From this directory, run:

```sh
docker compose run --build --rm smoke
```

The test uses a temporary SQLite database and does not download WikiText.

## Run the service locally

Use Python 3.10 or newer with Docker installed only if you want the container
workflow. Install the packages and generate the gRPC Python modules:

```sh
python -m pip install -r requirements.txt
python -m grpc_tools.protoc -I proto --python_out=src --grpc_python_out=src proto/search.proto
```

Then start the local service:

```sh
PYTHONPATH=src python -m search_engine.server --database data/search.sqlite3
```

The service listens on port `50051` by default. The smoke test demonstrates
the request shapes in `proto/search.proto`.

## Load a local WikiText raw file

`iter_wikitext_documents(path)` in `src/search_engine/wikitext_loader.py`
returns `(document_id, text)` pairs. A document ID contains the input file's
stem and source line number. This minimal loader expects a local file, such as
the `wiki.train.raw` file from WikiText-2; it does not download or preprocess
the full dataset automatically. Pass the resulting pairs to
`SQLiteInvertedIndex.index_documents(...)` or the gRPC `IndexDocuments` method.

## Current boundaries

This prototype does not implement sharding, replicas, incremental recovery,
deletion/version semantics, distributed coordination, query parsing, or a
production deployment. Those belong to later project stages.
