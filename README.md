# AWS Serverless RAG Assistant

A serverless chatbot that answers questions about company documents (finance, HR and IT policies), built on AWS. It uses retrieval-augmented generation (RAG): it finds the relevant document passages first, then asks an LLM to answer using only those passages, with sources.

> **Status:** the serverless skeleton is built and working end to end (UI → API → Lambda → DynamoDB, with documents in S3). The Amazon Bedrock retrieval and generation steps are in progress, and the Lambda currently returns a stub answer in their place.

## Architecture

```
Streamlit UI  ──HTTP POST /chat──▶  API Gateway (HTTP API)
                                          │
                                          ▼
                                   AWS Lambda (Python 3.12)
                                    │        │         │
                     chat history   │        │         │  retrieve + generate (in progress)
                                    ▼        │         ▼
                              DynamoDB       │   Bedrock Knowledge Base ──▶ S3 Vectors
                            (rag-session)    │         │
                                             │         └──▶ Claude on Bedrock (Converse API)
                                             ▼
                                   S3 (source PDFs + metadata)
```

| Component | Purpose |
|---|---|
| **S3** | Stores source PDFs, each with a `.metadata.json` sidecar (department, document type, year) for filtered retrieval |
| **API Gateway (HTTP API)** | Public `POST /chat` endpoint |
| **Lambda** | Orchestrates the request: loads chat history, retrieves context, calls the LLM, saves the turn |
| **DynamoDB** | Conversation memory, keyed by `session_id` (partition) and `ts` (sort), on-demand capacity |
| **Bedrock Knowledge Base + S3 Vectors** | Chunking, embeddings (Titan Text Embeddings V2) and vector search *(in progress)* |
| **Claude on Bedrock** | Answer generation with citations *(in progress)* |
| **Streamlit** | Chat UI with per-session memory |

## Repository layout

```
app/app.py                  Streamlit chat UI
lambda/lambda_function.py   Lambda handler: history, retrieval, generation, persistence
scripts/make_metadata.py    Writes .metadata.json sidecars for each PDF
```

## How it works

1. The UI sends `{"question": ..., "session_id": ...}` to `POST /chat`.
2. Lambda loads the last few turns for that session from DynamoDB.
3. `retrieve()` fetches relevant chunks from the Knowledge Base, filtered by metadata.
4. `call_llm()` sends the question, retrieved context and history to Claude through the Converse API.
5. The turn is saved to DynamoDB, and the answer, sources and latency are returned.

## Run it

**Prerequisites:** an AWS account, the AWS CLI configured for `us-east-1`, and Python 3.12.

```bash
pip install boto3 streamlit requests

# 1. Documents: put PDFs in docs/finance, docs/hr, docs/it
cd docs && python ../scripts/make_metadata.py
aws s3 sync . s3://<your-bucket>/ --exclude "*.py"

# 2. DynamoDB table: rag-session (partition key session_id: String, sort key ts: Number, on-demand)
# 3. Lambda: deploy lambda/lambda_function.py (Python 3.12); the role needs dynamodb:PutItem and dynamodb:Query on the table
# 4. API Gateway: HTTP API with POST /chat → the Lambda

# 5. UI: set API in app/app.py to your invoke URL, then
streamlit run app/app.py
```

Test the API directly:

```bash
curl -X POST https://<api-id>.execute-api.us-east-1.amazonaws.com/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the leave policy?", "session_id": "test1"}'
```

## Design decisions

- **Serverless:** pay per request, no servers to manage, and it scales automatically. The trade-off is cold starts (observed at about 300 ms cold vs about 50 ms warm). Clients are created outside the handler so warm invocations reuse them.
- **Managed RAG (Bedrock Knowledge Bases)** instead of a self-hosted vector database: less to operate, with built-in chunking, embeddings and sync.
- **S3 Vectors** as the vector store: low cost for a small corpus with no idle charges, compared with an always-on OpenSearch cluster.
- **Metadata sidecars** enable retrieval filters for access control (by department) and relevance (by year and document type).
- **Corpus de-duplication** before indexing, because duplicate chunks crowd out other relevant context.
- **No credentials in code:** Lambda authenticates through its IAM execution role.

## Roadmap

- [x] S3 document store with metadata
- [x] Lambda handler with DynamoDB chat memory
- [x] API Gateway HTTP API
- [x] Streamlit UI
- [ ] Bedrock Knowledge Base on S3 Vectors (ingestion and `Retrieve`)
- [ ] Generation with Claude through the Converse API, with citations
- [ ] Bedrock Guardrails on input and output
- [ ] Least-privilege IAM role for the Lambda
- [ ] Evaluation set and metrics (faithfulness, answer relevance, retrieval hit rate)
- [ ] CloudWatch dashboard and alarms
- [ ] Cognito authentication and department-based access filters
- [ ] Infrastructure as code (AWS CDK or Terraform)