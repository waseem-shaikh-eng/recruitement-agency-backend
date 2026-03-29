#!/usr/bin/env python3
import redis
import sys

def clear_redis_cache():
    """Clear Redis cache"""
    try:
        # Connect to Redis (adjust host/port if needed)
        r = redis.Redis(host='localhost', port=6379, db=0)
        
        # Test connection
        r.ping()
        print("Connected to Redis successfully")
        
        # Get current memory usage
        info = r.info('memory')
        print(f"Current Redis memory usage: {info['used_memory_human']}")
        
        # Clear all cache
        r.flushall()
        print("✅ All Redis cache cleared!")
        
        # Check memory after clearing
        info = r.info('memory')
        print(f"Memory usage after clearing: {info['used_memory_human']}")
        
    except redis.ConnectionError:
        print("❌ Could not connect to Redis. Is Redis running?")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

def clear_specific_patterns():
    """Clear specific cache patterns"""
    try:
        r = redis.Redis(host='localhost', port=6379, db=0)
        
        patterns = [
            'HALF_IMAGES#*',
            'FULL_IMAGES#*', 
            '*#*'  # User cache patterns
        ]
        
        total_deleted = 0
        for pattern in patterns:
            keys = r.keys(pattern)
            if keys:
                deleted = r.delete(*keys)
                total_deleted += deleted
                print(f"Deleted {deleted} keys matching '{pattern}'")
        
        print(f"✅ Total keys deleted: {total_deleted}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("Redis Cache Cleaner")
    print("1. Clear all cache (FLUSHALL)")
    print("2. Clear specific patterns only")
    
    choice = input("Choose option (1-2): ").strip()
    
    if choice == "1":
        clear_redis_cache()
    elif choice == "2":
        clear_specific_patterns()
    else:
        print("Invalid choice")