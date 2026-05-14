"""
Supabase client — uses service_role key so RLS is bypassed on the backend.
Tenant isolation is enforced by the application layer (tenant_id on every query).
"""
from __future__ import annotations

import os

from supabase import Client, create_client

_client: Client | None = None


def get_db() -> Client:
    """Return a module-level singleton Supabase client."""
    global _client
    if _client is None:
        url = os.environ["SUPABASE_URL"]
        key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        _client = create_client(url, key)
    return _client
