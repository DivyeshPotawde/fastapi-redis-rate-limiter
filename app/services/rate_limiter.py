
from app.database.redis_client import redis_client


# Redis Lua script: check and update the counter atomically
FIXED_WINDOW_SCRIPT = """
local current = tonumber(redis.call('GET', KEYS[1]) or '0')
local limit = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])

if current >= limit then
    local ttl = redis.call('PTTL', KEYS[1])     -- pptl-time left for expiration
    return {0, current, ttl}
end

current = redis.call('INCR', KEYS[1])          -- +1 req

if current == 1 then                           -- we set expiry time whem current=1
    redis.call('PEXPIRE', KEYS[1], window_ms)
end

local ttl = redis.call('PTTL', KEYS[1])         -- retrn success
return {1, current, ttl}                         -- 1 allowed, current , ttl-exp
"""


async def fixed_window_check(        #def functn
    user_id: str,
    limit: int,
    window_seconds: int,
) -> dict:
    """Check whether a request is allowed using Fixed Window."""

    redis_key = f"rate_limit:fixed:{user_id}"   #unique key ot each user

    result = await redis_client.eval(
        FIXED_WINDOW_SCRIPT,
        1,          #redis key
        redis_key, #counter
        limit,
        window_seconds * 1000,
    )

    allowed, count, ttl_ms = result

    return {                                #final response
        "allowed": bool(allowed),
        "limit": limit,
        "used": int(count),
        "remaining": max(0, limit - int(count)),
        "retry_after": max(0, (int(ttl_ms) + 999) // 1000),
        "algorithm": "fixed_window",
    }





# Token Bucket algorithm using Redis Lua
TOKEN_BUCKET_SCRIPT = """
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local window_ms = tonumber(ARGV[3])

-- Get Redis server time
local time = redis.call('TIME')
local now = tonumber(time[1]) + tonumber(time[2]) / 1000000

-- Read existing bucket state
local tokens = tonumber(redis.call('HGET', KEYS[1], 'tokens'))
local last_refill = tonumber(redis.call('HGET', KEYS[1], 'last_refill'))

-- First request starts with a full bucket
if tokens == nil then
    tokens = capacity
    last_refill = now
end

-- Refill tokens based on elapsed time
local elapsed = math.max(0, now - last_refill)
tokens = math.min(capacity, tokens + elapsed * refill_rate)

local allowed = 0
local retry_after = 0

-- Consume one token if available
if tokens >= 1 then
    tokens = tokens - 1
    allowed = 1
else
    retry_after = math.ceil((1 - tokens) / refill_rate)
end

-- Save updated bucket state
redis.call('HSET', KEYS[1],
    'tokens', tostring(tokens),
    'last_refill', tostring(now)
)

-- Remove inactive bucket state after a while
redis.call('PEXPIRE', KEYS[1], window_ms * 2)

return {allowed, tostring(tokens), retry_after}
"""


async def token_bucket_check(
    user_id: str,
    limit: int,
    window_seconds: int,
) -> dict:
    """Check a request using the Token Bucket algorithm."""

    redis_key = f"rate_limit:token:{user_id}"

    refill_rate = limit / window_seconds

    result = await redis_client.eval(
        TOKEN_BUCKET_SCRIPT,
        1,
        redis_key,
        limit,
        refill_rate,                        #limit / window_seconds
        window_seconds * 1000,    # seconds to milisec
    )

    allowed, tokens_left, retry_after = result

    remaining = int(float(tokens_left))

    return {
        "allowed": bool(allowed),
        "limit": limit,
        "used": round(limit - remaining, 2),
        "remaining": remaining,
        "retry_after": int(retry_after),
        "algorithm": "token_bucket",
    }


#algorithm selector

async def check_rate_limit(
    user_id: str,
    limit: int,
    window_seconds: int,
    algorithm: str = "token_bucket",
) -> dict:
    """Select and run the requested rate-limiting algorithm."""

    if algorithm == "fixed_window":   #functon call of f_w
        return await fixed_window_check(
            user_id,
            limit,
            window_seconds,
        )

    if algorithm == "token_bucket": #function call of T_B
        return await token_bucket_check(
            user_id,
            limit,
            window_seconds,
        )

    raise ValueError(f"Unsupported algorithm: {algorithm}")


async def reset_rate_limit_state(user_id: str) -> dict:
    """Reset both algorithm states for a user before a fresh test."""

    fixed_key = f"rate_limit:fixed:{user_id}"
    token_key = f"rate_limit:token:{user_id}"

    deleted = await redis_client.delete(fixed_key, token_key)

    return {
        "user_id": user_id,
        "deleted_keys": deleted,
        "message": "Rate limit state reset successfully"
    }