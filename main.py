"""Railpack entry point for the curated public edition."""
import os
from pathlib import Path

import uvicorn

if Path("public/corpora").is_dir():
    os.environ["LANTERN_HOME"] = "public"

from lantern.explore import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
