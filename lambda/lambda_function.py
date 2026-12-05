import json, time, uuid, boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table("rag-session")   # created once, reused (faster warm starts)

def retrieve(question):
    return []                                   # Bedrock KB later

def call_llm(question, context, history):
    return f"[stub] I would answer: {question} (I remember {len(history)} earlier turns)"

def load_history(session_id, n=6):
    r = table.query(KeyConditionExpression=Key("session_id").eq(session_id),
                    ScanIndexForward=False, Limit=n)
    return list(reversed(r.get("Items", [])))

def save_turn(session_id, q, a):
    table.put_item(Item={"session_id": session_id, "ts": int(time.time() * 1000),
                         "question": q, "answer": a})

def lambda_handler(event, context):
    t0 = time.time()
    body = json.loads(event.get("body") or "{}")
    q = body.get("question", "").strip()
    session_id = body.get("session_id") or str(uuid.uuid4())
    if not q:
        return {"statusCode": 400, "body": json.dumps({"error": "question required"})}
    history = load_history(session_id)
    chunks = retrieve(q)
    answer = call_llm(q, chunks, history)
    save_turn(session_id, q, answer)
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"answer": answer, "session_id": session_id, "sources": chunks,
                                "latency_ms": int((time.time() - t0) * 1000)})}