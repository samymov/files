#!/usr/bin/env python3
"""
MCP Conversational Agent using Anthropic's API with AWS Environment and Pinecone
This agent asks a series of questions and then engages in conversation with the user.
Stores conversation history and embeddings in Pinecone for semantic search.
"""

import os
import json
import boto3
from anthropic import Anthropic
from pinecone import Pinecone, ServerlessSpec
from typing import List, Dict, Optional
import logging
import time
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MCPConversationalAgent:
    """
    A conversational agent that uses MCP (Model Context Protocol) patterns
    to manage multi-turn conversations with structured question flows.
    Uses Pinecone for vector storage and conversation persistence.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        aws_region: str = 'us-east-1',
        pinecone_api_key: Optional[str] = None,
        pinecone_index_name: str = 'mcp-conversations'
    ):
        """
        Initialize the conversational agent.

        Args:
            api_key: Anthropic API key (if None, will try to get from AWS Secrets Manager)
            aws_region: AWS region for services
            pinecone_api_key: Pinecone API key (if None, will try to get from AWS Secrets Manager)
            pinecone_index_name: Name of the Pinecone index to use
        """
        self.aws_region = aws_region
        self.api_key = api_key or self._get_secret_from_aws('anthropic-api-key', 'api_key')
        self.client = Anthropic(api_key=self.api_key)
        self.conversation_history: List[Dict] = []
        self.user_profile: Dict = {}
        self.model = "claude-sonnet-4-5-20250929"

        # Initialize Pinecone
        self.pinecone_api_key = pinecone_api_key or self._get_secret_from_aws('pinecone-api-key', 'api_key')
        self.pinecone_index_name = pinecone_index_name
        self.pc = Pinecone(api_key=self.pinecone_api_key)
        self._initialize_pinecone_index()

    def _get_secret_from_aws(self, secret_name: str, key: str) -> str:
        """
        Retrieve secret from AWS Secrets Manager.

        Args:
            secret_name: Name of the secret in AWS Secrets Manager
            key: Key to extract from the secret JSON

        Returns:
            str: The secret value
        """
        try:
            secrets_client = boto3.client('secretsmanager', region_name=self.aws_region)

            response = secrets_client.get_secret_value(SecretId=secret_name)
            secret = json.loads(response['SecretString'])
            return secret.get(key, '')
        except Exception as e:
            logger.warning(f"Failed to retrieve secret '{secret_name}' from AWS Secrets Manager: {e}")

            # Fallback to environment variables
            env_var_map = {
                'anthropic-api-key': 'ANTHROPIC_API_KEY',
                'pinecone-api-key': 'PINECONE_API_KEY'
            }

            env_var = env_var_map.get(secret_name, secret_name.upper().replace('-', '_'))
            value = os.getenv(env_var, '')

            if not value:
                raise ValueError(f"No secret found for '{secret_name}'. Set {env_var} environment variable.")

            return value

    def _initialize_pinecone_index(self):
        """
        Initialize or connect to Pinecone index.
        Creates index if it doesn't exist.
        """
        try:
            # Check if index exists
            existing_indexes = [index.name for index in self.pc.list_indexes()]

            if self.pinecone_index_name not in existing_indexes:
                logger.info(f"Creating Pinecone index: {self.pinecone_index_name}")

                # Create index with appropriate dimensions for embeddings
                # Using 1024 dimensions for potential future embedding models
                self.pc.create_index(
                    name=self.pinecone_index_name,
                    dimension=1024,
                    metric='cosine',
                    spec=ServerlessSpec(
                        cloud='aws',
                        region=self.aws_region
                    )
                )

                # Wait for index to be ready
                while not self.pc.describe_index(self.pinecone_index_name).status['ready']:
                    time.sleep(1)

                logger.info(f"Pinecone index '{self.pinecone_index_name}' created successfully")
            else:
                logger.info(f"Connected to existing Pinecone index: {self.pinecone_index_name}")

            # Get index instance
            self.index = self.pc.Index(self.pinecone_index_name)

        except Exception as e:
            logger.error(f"Failed to initialize Pinecone index: {e}")
            raise

    def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using a simple approach.
        In production, you'd use a proper embedding model.

        Args:
            text: Text to embed

        Returns:
            List[float]: Embedding vector
        """
        # For demonstration, we'll create a simple hash-based embedding
        # In production, use a proper embedding model like Voyage AI, OpenAI, or Cohere
        import hashlib

        # Create a deterministic embedding from text hash
        text_hash = hashlib.sha256(text.encode()).digest()

        # Convert to normalized vector of appropriate dimension
        embedding = []
        for i in range(0, 1024):
            byte_index = i % len(text_hash)
            value = (text_hash[byte_index] / 255.0) * 2 - 1  # Normalize to [-1, 1]
            embedding.append(value)

        # Normalize the vector
        magnitude = sum(x**2 for x in embedding) ** 0.5
        normalized_embedding = [x / magnitude for x in embedding]

        return normalized_embedding

    def _store_conversation_in_pinecone(self, session_id: str):
        """
        Store conversation history in Pinecone with vector embeddings.

        Args:
            session_id: Unique session identifier
        """
        try:
            # Create a summary of the conversation for embedding
            conversation_text = "\n".join([
                f"{msg['role']}: {msg['content']}"
                for msg in self.conversation_history
            ])

            # Generate embedding
            embedding = self._generate_embedding(conversation_text)

            # Prepare metadata
            metadata = {
                'session_id': session_id,
                'timestamp': datetime.utcnow().isoformat(),
                'message_count': len(self.conversation_history),
                'user_profile': json.dumps(self.user_profile),
                'conversation_snippet': conversation_text[:1000]  # First 1000 chars for preview
            }

            # Upsert to Pinecone
            self.index.upsert(
                vectors=[
                    {
                        'id': f"{session_id}_{int(time.time())}",
                        'values': embedding,
                        'metadata': metadata
                    }
                ],
                namespace='conversations'
            )

            logger.info(f"Conversation stored in Pinecone for session {session_id}")

        except Exception as e:
            logger.error(f"Failed to store conversation in Pinecone: {e}")

    def _load_conversation_from_pinecone(self, session_id: str) -> bool:
        """
        Load the most recent conversation from Pinecone for a given session.

        Args:
            session_id: Unique session identifier

        Returns:
            bool: True if conversation was loaded successfully
        """
        try:
            # Query for this session's conversations
            query_response = self.index.query(
                vector=[0.0] * 1024,  # Dummy vector for metadata filtering
                filter={'session_id': session_id},
                top_k=1,
                include_metadata=True,
                namespace='conversations'
            )

            if query_response.matches:
                match = query_response.matches[0]
                metadata = match.metadata

                # Note: Pinecone doesn't store the full conversation history in metadata
                # In production, you'd store the full history in a separate database
                # and use Pinecone for semantic search
                self.user_profile = json.loads(metadata.get('user_profile', '{}'))

                logger.info(f"Conversation metadata loaded from Pinecone for session {session_id}")
                return True

            return False

        except Exception as e:
            logger.error(f"Failed to load conversation from Pinecone: {e}")
            return False

    def search_similar_conversations(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Search for similar past conversations using semantic search.

        Args:
            query: Search query
            top_k: Number of results to return

        Returns:
            List[Dict]: Similar conversations with metadata
        """
        try:
            # Generate embedding for query
            query_embedding = self._generate_embedding(query)

            # Search in Pinecone
            results = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True,
                namespace='conversations'
            )

            similar_conversations = []
            for match in results.matches:
                similar_conversations.append({
                    'score': match.score,
                    'session_id': match.metadata.get('session_id'),
                    'timestamp': match.metadata.get('timestamp'),
                    'snippet': match.metadata.get('conversation_snippet', '')
                })

            return similar_conversations

        except Exception as e:
            logger.error(f"Failed to search similar conversations: {e}")
            return []

    def ask_initial_questions(self, questions: List[str]) -> Dict:
        """
        Ask a series of initial questions to gather user information.

        Args:
            questions: List of questions to ask

        Returns:
            Dict: Collected answers mapped to questions
        """
        answers = {}

        print("\n=== Initial Questions ===\n")

        for i, question in enumerate(questions, 1):
            # Create a context-aware prompt
            system_prompt = self._build_system_prompt(is_onboarding=True)

            # Build conversation context
            messages = self.conversation_history.copy()
            messages.append({
                "role": "user",
                "content": f"Please ask me this question in a friendly way: {question}"
            })

            # Get Claude's formulation of the question
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=system_prompt,
                messages=messages
            )

            formatted_question = response.content[0].text
            print(f"Agent: {formatted_question}")

            # Get user's answer
            user_answer = input("You: ").strip()

            # Store the interaction
            self.conversation_history.append({
                "role": "user",
                "content": formatted_question
            })
            self.conversation_history.append({
                "role": "assistant",
                "content": user_answer
            })

            answers[question] = user_answer
            self.user_profile[f"question_{i}"] = {
                "question": question,
                "answer": user_answer
            }

        # Acknowledge completion
        self._acknowledge_onboarding_complete()

        return answers

    def _acknowledge_onboarding_complete(self):
        """Send a message acknowledging the completion of onboarding questions."""
        system_prompt = self._build_system_prompt(is_onboarding=False)

        messages = self.conversation_history.copy()
        messages.append({
            "role": "user",
            "content": "Thank you for answering those questions. Please acknowledge and transition to open conversation."
        })

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=system_prompt,
            messages=messages
        )

        acknowledgment = response.content[0].text
        print(f"\nAgent: {acknowledgment}\n")

        self.conversation_history.append({
            "role": "user",
            "content": "Onboarding complete"
        })
        self.conversation_history.append({
            "role": "assistant",
            "content": acknowledgment
        })

    def _build_system_prompt(self, is_onboarding: bool = False) -> str:
        """
        Build the system prompt with context about the user and conversation state.

        Args:
            is_onboarding: Whether we're in onboarding mode

        Returns:
            str: The system prompt
        """
        base_prompt = """You are a helpful conversational AI assistant. You communicate in a friendly,
natural way and remember context from previous interactions."""

        if is_onboarding:
            base_prompt += """

You are currently in onboarding mode, asking the user initial questions to get to know them better.
Ask questions in a warm, conversational manner."""
        else:
            base_prompt += """

You have completed the initial onboarding questions. Now engage in natural conversation with the user,
keeping in mind what you've learned about them."""

        if self.user_profile:
            base_prompt += f"""

User Profile Information:
{json.dumps(self.user_profile, indent=2)}

Use this information to personalize your responses and provide relevant assistance."""

        return base_prompt

    def chat(self, user_message: Optional[str] = None, session_id: Optional[str] = None) -> str:
        """
        Continue the conversation with the user.

        Args:
            user_message: The user's message (if None, will prompt for input)
            session_id: Optional session ID for persistence

        Returns:
            str: The assistant's response
        """
        if user_message is None:
            user_message = input("You: ").strip()

        if not user_message:
            return ""

        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })

        # Build system prompt with current context
        system_prompt = self._build_system_prompt(is_onboarding=False)

        try:
            # Get response from Claude
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                system=system_prompt,
                messages=self.conversation_history
            )

            assistant_message = response.content[0].text

            # Add assistant response to history
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })

            # Store in Pinecone if session_id provided
            if session_id:
                self._store_conversation_in_pinecone(session_id)

            return assistant_message

        except Exception as e:
            logger.error(f"Error in chat: {e}")
            return f"I apologize, but I encountered an error: {str(e)}"

    def run_conversation_loop(self, session_id: Optional[str] = None):
        """
        Run the main conversation loop.

        Args:
            session_id: Optional session ID for persistence
        """
        print("\n=== Starting Conversation Loop ===")
        print("Type 'quit' or 'exit' to end the conversation.")
        print("Type 'search: <query>' to search similar past conversations.\n")

        while True:
            user_input = input("You: ").strip()

            if user_input.lower() in ['quit', 'exit', 'bye']:
                print("\nAgent: Goodbye! It was nice talking with you.")
                if session_id:
                    self._store_conversation_in_pinecone(session_id)
                break

            if not user_input:
                continue

            # Check for search command
            if user_input.lower().startswith('search:'):
                query = user_input[7:].strip()
                print("\nSearching for similar conversations...")
                similar = self.search_similar_conversations(query)

                if similar:
                    print("\nSimilar conversations found:")
                    for i, conv in enumerate(similar, 1):
                        print(f"\n{i}. Score: {conv['score']:.3f}")
                        print(f"   Session: {conv['session_id']}")
                        print(f"   Time: {conv['timestamp']}")
                        print(f"   Snippet: {conv['snippet'][:200]}...")
                else:
                    print("No similar conversations found.")
                print()
                continue

            response = self.chat(user_input, session_id)
            print(f"Agent: {response}\n")


def main():
    """
    Main function to run the conversational agent.
    """
    # Initialize agent with AWS configuration
    aws_region = os.getenv('AWS_REGION', 'us-east-1')
    pinecone_index = os.getenv('PINECONE_INDEX_NAME', 'mcp-conversations')

    agent = MCPConversationalAgent(
        aws_region=aws_region,
        pinecone_index_name=pinecone_index
    )

    # Define initial questions to ask
    initial_questions = [
        "What is your name?",
        "What brings you here today?",
        "What are your main interests or hobbies?",
        "Is there anything specific you'd like help with?"
    ]

    # Generate a session ID (in production, this might come from your application)
    import uuid
    session_id = str(uuid.uuid4())

    print("=" * 60)
    print("MCP Conversational Agent - AWS + Pinecone")
    print("=" * 60)

    # Ask initial questions
    answers = agent.ask_initial_questions(initial_questions)

    # Start open-ended conversation
    agent.run_conversation_loop(session_id=session_id)

    print("\n=== Conversation Summary ===")
    print(f"Session ID: {session_id}")
    print(f"Total messages: {len(agent.conversation_history)}")
    print(f"User profile collected: {json.dumps(agent.user_profile, indent=2)}")


if __name__ == "__main__":
    main()
