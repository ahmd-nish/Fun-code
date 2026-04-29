"""Re-exports DB/Redis FastAPI dependencies from the config layer.

Import from here, not from src.config directly, so that the
dependency layer stays the single source of truth for DI.
"""

from src.config.database import get_db
from src.config.redis import get_redis

__all__ = ["get_db", "get_redis"]
