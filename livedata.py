import hashlib
from fastapi import FastAPI 
import json
import uvicorn
import httpx
import redis
app = FastAPI()

try:
    redis_conn = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    redis_conn.ping()
    CACHE_ENABLED = True
except redis.exceptions.ConnectionError:
    CACHE_ENABLED = False

if CACHE_ENABLED:
    print("Redis connected. Caching is ON.")
else:
    print("Redis not found. Caching is OFF.")
@app.get("/")
async def root():
    return {"message": "Hello World"}

def cachedata(method, content:list):
    arg, matches = content[0], content[1] 
    input_data_str = json.dumps(arg, sort_keys=True)
    input_hash = hashlib.sha256(input_data_str.encode()).hexdigest()
    cache_key = f"rail_sim_cache:{input_hash}"
    if method == 'GET':
        cached_result = redis_conn.get(cache_key)
        if cached_result:
            return json.loads(cached_result)['data']
        else:
            return False
    elif method == 'POST':
        result_to_cache = json.dumps({"data":matches})
        redis_conn.set(cache_key,result_to_cache)
        return "Cache updated!"

@app.get("/trainsearch/{train_name}")
async def trainsearch(train_name:str):
    if CACHE_ENABLED:
        cached_result = cachedata('GET', [f"search:{train_name}",''])
        if cached_result:
            return cached_result
    with open("livedata.json") as e:
        content = e.read()
        content = json.loads(content)
        content = content['data']
        content = [i['train_name'] for i in content]
        matches = [i for i in content if train_name.lower() in i.lower()]
        if CACHE_ENABLED:
            cachedata('POST', [f"search:{train_name}", matches])
        return matches

@app.get("/traininfo/{train_name}")
async def traininfo(train_name: str | None= None):
    url = "https://railradar.in/api/v1/trains/live-map"
    headers = {
        'x-api-key': 'rri_eyJleHAiOjE4MTgzNTA5MDM1OTMsImlhdCI6MTc1ODM1MDkwMzU5MywidHlwZSI6ImludGVybmFsIiwicm5kIjoiYWJjZGVmZ2hqaWtsIn0=_ODUzN2NmMTZhZjAzNDgyYzZjYzIyOWRiYjQ2NmFmOWFmMTk0M2NhZjE2OTg4YjMyY2NmZWUzZjRjZGQ2OGRkMw==',
        'Cookie': 'user_id=ca319a54450a46e7929a2b79a31592c8'
    }
    if CACHE_ENABLED:
        cached_result = cachedata('GET', [f"traininfo:{train_name}",''])
        if cached_result:
            return cached_result
    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()
    data = response.json()
    ready_data = json.dumps(data, indent=4)
    with open ("livedata.json", 'w') as e:
        e.write(ready_data)

    data = data['data']
    print(train_name)
    cont = [i['train_name'] for i in data]
    matches = [i for i in cont if train_name.lower() in i.lower()]
    print(matches)
    for i in data:
        # print(i['train_name'].lower()==train_name.lower())
        if i['train_name'].lower() == train_name.lower():
            if CACHE_ENABLED:
                cachedata('POST', [f"traininfo:{train_name}", i])
            return i
    return 'Specify'

if __name__ == "__main__":
    uvicorn.run(app, port=8000)
