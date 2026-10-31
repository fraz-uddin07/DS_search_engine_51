from __future__ import annotations

import sys
from concurrent import futures
from pathlib import Path

import grpc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import search_pb2
import search_pb2_grpc
from search_engine.index import SQLiteInvertedIndex
from search_engine.service import SearchService
from search_engine.wikitext_loader import iter_wikitext_documents


def test_wikitext_to_grpc_search(tmp_path):
    raw = tmp_path / "wiki.test.raw"
    raw.write_text(
        "= Space =\nMars is a planet.\n\nJupiter is a gas giant.\n",
        encoding="utf-8",
    )
    documents = list(iter_wikitext_documents(raw))
    assert len(documents) == 3
    assert documents[0][1] == "Space"

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    search_pb2_grpc.add_SearchServiceServicer_to_server(
        SearchService(SQLiteInvertedIndex(tmp_path / "test.sqlite3")), server
    )
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    channel = grpc.insecure_channel(f"127.0.0.1:{port}")
    try:
        stub = search_pb2_grpc.SearchServiceStub(channel)
        indexed = stub.IndexDocuments(
            search_pb2.IndexDocumentsRequest(
                documents=[
                    search_pb2.Document(id=doc_id, text=text)
                    for doc_id, text in documents
                ]
            ),
            timeout=5,
        )
        assert indexed.indexed_count == 3

        response = stub.Search(search_pb2.SearchRequest(query="planet Mars", top_k=2), timeout=5)
        assert response.results
        assert response.results[0].document_id == documents[1][0]
    finally:
        channel.close()
        server.stop(grace=0).wait()
