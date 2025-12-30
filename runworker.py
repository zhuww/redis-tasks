#!/usr/bin/env python3
import sys
from rq import Worker
import redis

# Preload libraries
from settings import *
import tasks

# Provide queue names to listen to as arguments to this script,
# similar to rq worker

def main():
    my_connection = redis.Redis(
        host=REDIS_HOST, 
        port=REDIS_PORT, 
        db=REDIS_DB, 
        password=REDIS_PASSWORD
    )
    
    qs = sys.argv[1:] or ['high', 'default', 'low']
    
    # 创建队列实例
    queues = []
    for q_name in qs:
        from rq import Queue
        q = Queue(q_name, connection=my_connection)
        queues.append(q)
    
    w = Worker(queues, connection=my_connection)
    w.work()

if __name__ == "__main__":
    main()
