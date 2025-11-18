# MCP Conversational Agent with AWS and Pinecone

A production-ready conversational AI agent built using Anthropic's Claude API with the Model Context Protocol (MCP) pattern. The agent asks structured onboarding questions and then engages in natural conversation, storing all interactions in Pinecone for semantic search and retrieval.

## Features

- **Structured Onboarding**: Ask a series of initial questions to build user profiles
- **Multi-turn Conversations**: Maintain context across the entire conversation
- **Semantic Search**: Search past conversations using vector embeddings in Pinecone
- **AWS Integration**: Secure credential management using AWS Secrets Manager
- **AWS Lambda Ready**: Includes Lambda handler for serverless deployment
- **Conversation Persistence**: Store conversation history and embeddings in Pinecone
- **Production Ready**: Comprehensive error handling and logging

## Architecture

```
┌─────────────────┐
│  User Input     │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────┐
│  MCP Conversational Agent   │
│  ┌─────────────────────┐   │
│  │  Question Flow      │   │
│  │  - Onboarding       │   │
│  │  - Profile Building │   │
│  └─────────────────────┘   │
│  ┌─────────────────────┐   │
│  │  Chat Engine        │   │
│  │  - Context Aware    │   │
│  │  - Multi-turn       │   │
│  └─────────────────────┘   │
└──────────┬──────────────────┘
           │
           ├──────────────────┐
           │                  │
           ▼                  ▼
┌──────────────────┐  ┌──────────────────┐
│  Anthropic API   │  │  Pinecone DB     │
│  - Claude 4.5    │  │  - Embeddings    │
│  - Sonnet Model  │  │  - Search        │
└──────────────────┘  │  - Persistence   │
                      └──────────────────┘
           │
           ▼
┌──────────────────────┐
│  AWS Services        │
│  - Secrets Manager   │
│  - Lambda (optional) │
└──────────────────────┘
```

## Prerequisites

- Python 3.11+
- AWS Account with configured credentials
- Anthropic API key
- Pinecone account and API key

## Installation

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd <your-repo-name>
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up environment variables

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 4. Configure AWS credentials

```bash
# Option 1: AWS CLI
aws configure

# Option 2: Environment variables (already in .env)
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_REGION=us-east-1
```

### 5. Set up AWS Secrets Manager (Recommended)

```bash
python aws_config.py setup
```

This will interactively prompt you to store your API keys in AWS Secrets Manager.

Alternatively, you can create secrets manually:

```bash
# Store Anthropic API key
aws secretsmanager create-secret \
    --name anthropic-api-key \
    --secret-string '{"api_key":"your-anthropic-key"}' \
    --region us-east-1

# Store Pinecone API key
aws secretsmanager create-secret \
    --name pinecone-api-key \
    --secret-string '{"api_key":"your-pinecone-key"}' \
    --region us-east-1
```

## Usage

### Running Locally

#### Basic Usage

```bash
python mcp_conversational_agent.py
```

This will:
1. Initialize the agent
2. Ask you a series of onboarding questions
3. Transition to open-ended conversation
4. Store all interactions in Pinecone

#### Programmatic Usage

```python
from mcp_conversational_agent import MCPConversationalAgent

# Initialize agent
agent = MCPConversationalAgent(
    aws_region='us-east-1',
    pinecone_index_name='mcp-conversations'
)

# Ask initial questions
questions = [
    "What is your name?",
    "What are you interested in?",
    "How can I help you today?"
]
answers = agent.ask_initial_questions(questions)

# Continue conversation
import uuid
session_id = str(uuid.uuid4())

while True:
    user_input = input("You: ")
    if user_input.lower() in ['quit', 'exit']:
        break

    response = agent.chat(user_input, session_id=session_id)
    print(f"Agent: {response}")
```

#### Search Past Conversations

Within the conversation loop, you can search for similar past conversations:

```
You: search: machine learning topics
```

### AWS Lambda Deployment

#### 1. Package the code

```bash
# Create deployment package
mkdir package
pip install -r requirements.txt -t package/
cp mcp_conversational_agent.py package/
cp aws_config.py package/
cd package
zip -r ../deployment.zip .
cd ..
```

#### 2. Create Lambda function

```bash
aws lambda create-function \
    --function-name mcp-conversational-agent \
    --runtime python3.11 \
    --role arn:aws:iam::YOUR_ACCOUNT:role/lambda-execution-role \
    --handler aws_config.lambda_handler \
    --zip-file fileb://deployment.zip \
    --timeout 60 \
    --memory-size 512 \
    --environment Variables="{AWS_REGION=us-east-1,PINECONE_INDEX_NAME=mcp-conversations}"
```

#### 3. Invoke Lambda function

```bash
# Initialize conversation
aws lambda invoke \
    --function-name mcp-conversational-agent \
    --payload '{"action":"init","session_id":"test-123"}' \
    response.json

# Send message
aws lambda invoke \
    --function-name mcp-conversational-agent \
    --payload '{"action":"chat","session_id":"test-123","message":"Hello!"}' \
    response.json

# Search conversations
aws lambda invoke \
    --function-name mcp-conversational-agent \
    --payload '{"action":"search","query":"machine learning"}' \
    response.json
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `AWS_REGION` | AWS region for services | `us-east-1` |
| `AWS_ACCESS_KEY_ID` | AWS access key | - |
| `AWS_SECRET_ACCESS_KEY` | AWS secret key | - |
| `ANTHROPIC_API_KEY` | Anthropic API key (if not using Secrets Manager) | - |
| `ANTHROPIC_SECRET_NAME` | AWS Secrets Manager secret name for Anthropic key | `anthropic-api-key` |
| `PINECONE_API_KEY` | Pinecone API key (if not using Secrets Manager) | - |
| `PINECONE_SECRET_NAME` | AWS Secrets Manager secret name for Pinecone key | `pinecone-api-key` |
| `PINECONE_INDEX_NAME` | Name of Pinecone index | `mcp-conversations` |
| `LOG_LEVEL` | Logging level | `INFO` |

### Customizing Questions

Edit the `initial_questions` list in `mcp_conversational_agent.py`:

```python
initial_questions = [
    "What is your name?",
    "What brings you here today?",
    "What are your main interests or hobbies?",
    "Is there anything specific you'd like help with?"
]
```

### Customizing the Agent Behavior

Modify the `_build_system_prompt()` method to change the agent's personality and behavior:

```python
def _build_system_prompt(self, is_onboarding: bool = False) -> str:
    base_prompt = """You are a [your custom description]..."""
    # Add your customizations
    return base_prompt
```

## Pinecone Setup

### Creating the Index

The agent automatically creates a Pinecone index if it doesn't exist. The index is configured with:

- **Dimension**: 1024 (for embedding vectors)
- **Metric**: Cosine similarity
- **Spec**: AWS Serverless in your specified region

### Manual Index Creation

If you prefer to create the index manually:

```python
from pinecone import Pinecone, ServerlessSpec

pc = Pinecone(api_key='your-api-key')

pc.create_index(
    name='mcp-conversations',
    dimension=1024,
    metric='cosine',
    spec=ServerlessSpec(
        cloud='aws',
        region='us-east-1'
    )
)
```

## Advanced Features

### Semantic Search

The agent stores conversation embeddings in Pinecone, enabling semantic search:

```python
# Search for similar conversations
results = agent.search_similar_conversations(
    query="machine learning discussions",
    top_k=5
)

for result in results:
    print(f"Score: {result['score']}")
    print(f"Session: {result['session_id']}")
    print(f"Snippet: {result['snippet']}")
```

### Custom Embeddings

The example uses a simple hash-based embedding for demonstration. For production, integrate a proper embedding model:

```python
def _generate_embedding(self, text: str) -> List[float]:
    # Option 1: Use Voyage AI
    import voyageai
    vo = voyageai.Client()
    result = vo.embed([text], model="voyage-2")
    return result.embeddings[0]

    # Option 2: Use OpenAI
    import openai
    response = openai.Embedding.create(
        input=text,
        model="text-embedding-3-large"
    )
    return response['data'][0]['embedding']

    # Option 3: Use Cohere
    import cohere
    co = cohere.Client('your-api-key')
    response = co.embed(texts=[text])
    return response.embeddings[0]
```

## Monitoring and Logging

The agent uses Python's built-in logging. Configure log level:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

For production, integrate with AWS CloudWatch:

```python
import watchtower

logger = logging.getLogger(__name__)
logger.addHandler(watchtower.CloudWatchLogHandler())
```

## Security Best Practices

1. **Never commit API keys** to version control
2. **Use AWS Secrets Manager** for production deployments
3. **Enable IAM roles** for Lambda functions instead of access keys
4. **Use VPC endpoints** for Pinecone if available
5. **Implement rate limiting** for production applications
6. **Sanitize user inputs** before processing
7. **Enable CloudTrail** for audit logging

## Troubleshooting

### Issue: "No API key found"

**Solution**: Ensure you've set up AWS Secrets Manager or environment variables correctly.

```bash
# Check if secret exists
aws secretsmanager describe-secret --secret-id anthropic-api-key

# Or set environment variable
export ANTHROPIC_API_KEY=your-key
```

### Issue: "Pinecone index not found"

**Solution**: The agent creates the index automatically. Ensure you have:
- Valid Pinecone API key
- Sufficient permissions
- Correct region configuration

### Issue: "AWS credentials not found"

**Solution**: Configure AWS credentials:

```bash
aws configure
# or
export AWS_ACCESS_KEY_ID=your-key
export AWS_SECRET_ACCESS_KEY=your-secret
```

### Issue: Lambda timeout

**Solution**: Increase Lambda timeout and memory:

```bash
aws lambda update-function-configuration \
    --function-name mcp-conversational-agent \
    --timeout 60 \
    --memory-size 1024
```

## Performance Optimization

### For High-Volume Applications

1. **Use connection pooling** for Pinecone
2. **Implement caching** for frequent queries
3. **Batch operations** where possible
4. **Use async/await** for concurrent requests

```python
import asyncio
from anthropic import AsyncAnthropic

async def chat_async(self, user_message: str):
    client = AsyncAnthropic(api_key=self.api_key)
    response = await client.messages.create(
        model=self.model,
        messages=self.conversation_history
    )
    return response.content[0].text
```

## Cost Estimation

### Anthropic API Costs
- Claude Sonnet 4.5: ~$3 per million input tokens, ~$15 per million output tokens
- Typical conversation: 2,000-5,000 tokens
- Estimated cost per conversation: $0.02-$0.10

### Pinecone Costs
- Serverless: Pay per usage
- ~$0.01 per 100,000 queries
- Storage: Included in base plan

### AWS Costs
- Secrets Manager: $0.40/secret/month
- Lambda: Free tier includes 1M requests/month
- Minimal cost for typical usage

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- Open an issue on GitHub
- Check existing documentation
- Review AWS and Pinecone documentation

## Roadmap

- [ ] Add streaming responses
- [ ] Implement conversation branching
- [ ] Add multi-user support
- [ ] Integrate with more embedding models
- [ ] Add conversation analytics
- [ ] Create web interface
- [ ] Add voice input/output
- [ ] Implement conversation export

## Credits

Built with:
- [Anthropic Claude](https://www.anthropic.com/)
- [Pinecone](https://www.pinecone.io/)
- [AWS](https://aws.amazon.com/)
