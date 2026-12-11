"""PyFinder - Contact Store: Load, decrypt, and search contacts"""
import json
import base64
import os
import sys
from pathlib import Path
from typing import List, Dict, Optional

import pandas as pd

from config import CONTACTS_ENC, CONTACTS_RESOURCE, XOR_KEY, SEARCH_FIELDS, MAX_RESULTS


class ContactStore:
    """Manages encrypted contact data with fast search."""

    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self._loaded = False

    def load(self, force: bool = False) -> bool:
        """Load and decrypt contacts. Set force=True to refresh cached data."""
        if not force and self._loaded and self.df is not None:
            return True

        # Prefer the writable, user-specific copy; fall back to bundled resources.
        source_path = CONTACTS_ENC if CONTACTS_ENC.exists() else CONTACTS_RESOURCE
        if not source_path.exists():
            return False

        try:
            with open(source_path, "r", encoding="utf-8") as f:
                payload = json.load(f)

            encrypted_bytes = base64.b64decode(payload["data"])
            plain_bytes = bytes(
                value ^ XOR_KEY[index % len(XOR_KEY)]
                for index, value in enumerate(encrypted_bytes)
            )
            data = json.loads(plain_bytes.decode("utf-8"))
            self.df = pd.DataFrame(data)
            self.df = self.df.fillna("")
            # Ensure all search fields exist
            for field in SEARCH_FIELDS:
                if field not in self.df.columns:
                    self.df[field] = ""
            self.df["Department"] = self.df["Department"].astype(str).str.strip()
            self.df["Group"] = self.df["Group"].astype(str).str.strip()
            self._loaded = True
            return True
        except Exception as e:
            print(f"[ContactStore] Load failed: {e}")
            self.df = None
            self._loaded = False
            return False

    def is_loaded(self) -> bool:
        return self._loaded and self.df is not None and len(self.df) > 0

    def count(self) -> int:
        return len(self.df) if self.is_loaded() else 0

    def search(self, query: str) -> List[Dict]:
        """Search contacts across all fields. Returns list of dicts (max MAX_RESULTS)."""
        if not self.is_loaded() or not query.strip():
            return []

        q = query.lower().strip()
        df = self.df

        # Vectorized search across all fields
        mask = pd.Series(False, index=df.index)
        for field in SEARCH_FIELDS:
            if field in df.columns:
                mask |= df[field].astype(str).str.lower().str.contains(q, na=False, regex=False)

        results = df[mask].head(MAX_RESULTS)
        return results.to_dict("records")

    def get_all(self) -> List[Dict]:
        """Return all contacts as list of dicts."""
        if not self.is_loaded():
            return []
        return self.df.to_dict("records")


# Singleton instance
_store_instance: Optional[ContactStore] = None


def get_store() -> ContactStore:
    global _store_instance
    if _store_instance is None:
        _store_instance = ContactStore()
    return _store_instance