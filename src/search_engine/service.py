from __future__ import annotations

import search_pb2
import search_pb2_grpc
from .index import SQLiteInvertedIndex


class SearchService(search_pb2_grpc.SearchServiceServicer):
    def __init__(self, index: SQLiteInvertedIndex):
        self.index = index

    def IndexDocuments(self, request, context):
        del context
        documents = [(document.id, document.text) for document in request.documents]
        return search_pb2.IndexDocumentsResponse(
            indexed_count=self.index.index_documents(documents)
        )

    def Search(self, request, context):
        del context
        results = self.index.search(request.query, request.top_k or 10)
        return search_pb2.SearchResponse(
            results=[
                search_pb2.SearchResult(
                    document_id=str(result["document_id"]),
                    text=str(result["text"]),
                    score=float(result["score"]),
                )
                for result in results
            ]
        )
