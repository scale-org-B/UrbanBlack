import redis
from src.config.config import REDIS_URL

def get_redis_client():
    return redis.from_url(REDIS_URL)