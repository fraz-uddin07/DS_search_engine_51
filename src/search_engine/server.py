from __future__ import annotations

import argparse
from concurrent import futures
from pathlib import Path

import grpc

import search_pb2_grpc
from .index import SQLiteInvertedIndex
from .service import SearchService


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local search gRPC service.")
    parser.add_argument("--database", default="data/search.sqlite3")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=50051)
    args = parser.parse_args()

    database = Path(args.database)
    database.parent.mkdir(parents=True, exist_ok=True)
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    search_pb2_grpc.add_SearchServiceServicer_to_server(
        SearchService(SQLiteInvertedIndex(database)), server
    )
    server.add_insecure_port(f"{args.host}:{args.port}")
    server.start()
    print(f"Search service listening on {args.host}:{args.port}; database={database}")
    server.wait_for_termination()


if __name__ == "__main__":
    main()
