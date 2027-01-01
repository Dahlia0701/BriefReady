from ..config import settings
from . import local, supabase


def store():
    return supabase if settings.accounts == "supabase" else local
