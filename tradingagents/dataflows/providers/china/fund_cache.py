"""基金数据缓存管理器 - MongoDB TTL 缓存"""
from datetime import datetime, timezone
from typing import Optional, Any
import logging

logger = logging.getLogger(__name__)


class FundCacheManager:
    """MongoDB TTL 缓存管理器"""

    CACHE_COLLECTION = "fund_cache"
    TTL_MAP = {
        "nav": 3600,
        "holdings": 86400,
        "info": 86400,
        "manager": 86400,
        "rating": 604800,
        "ranking": 604800,
        "screening": 3600,
        "etf_spot": 300,
        "news": 1800,
    }

    def __init__(self, db):
        self.db = db
        self.collection = db[self.CACHE_COLLECTION]
        self._ensure_indexes()

    def _ensure_indexes(self):
        try:
            self.collection.create_index("cache_key", unique=True)
            self.collection.create_index("created_at", expireAfterSeconds=604800)
        except Exception as e:
            logger.warning(f"FundCacheManager 索引创建失败（可能已存在）: {e}")

    async def get(self, cache_key: str) -> Optional[dict]:
        doc = await self.collection.find_one({"cache_key": cache_key})
        if not doc:
            return None
        ttl = self.TTL_MAP.get(doc.get("data_type", ""), 3600)
        created_at = doc["created_at"]
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - created_at).total_seconds()
        if age > ttl:
            return None
        return doc.get("data")

    async def set(self, cache_key: str, data: Any, data_type: str):
        await self.collection.update_one(
            {"cache_key": cache_key},
            {"$set": {
                "data": data,
                "data_type": data_type,
                "created_at": datetime.now(timezone.utc)
            }},
            upsert=True
        )

    async def invalidate(self, cache_key: str):
        await self.collection.delete_one({"cache_key": cache_key})
