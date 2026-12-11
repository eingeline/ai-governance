import argparse
from src.ingestion.indexer import ingest
if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--rebuild", action="store_true")
    ingest(p.parse_args().rebuild)
