import os
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")


if not SUPABASE_URL:
    raise RuntimeError("SUPABASE_URL must be set in .env")

if not SUPABASE_KEY:
    raise RuntimeError("SUPABASE_KEY must be set in .env")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def new_client() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)