#!/usr/bin/env python3
"""
Example usage of the MCP Conversational Agent
Demonstrates various features and integration patterns
"""

import os
import uuid
from mcp_conversational_agent import MCPConversationalAgent


def example_basic_usage():
    """
    Example 1: Basic usage with default configuration
    """
    print("\n" + "="*60)
    print("Example 1: Basic Usage")
    print("="*60 + "\n")

    # Initialize agent
    agent = MCPConversationalAgent(
        aws_region=os.getenv('AWS_REGION', 'us-east-1')
    )

    # Define questions
    questions = [
        "What is your name?",
        "What would you like to talk about?"
    ]

    # Create session
    session_id = str(uuid.uuid4())
    print(f"Session ID: {session_id}\n")

    # Ask questions
    answers = agent.ask_initial_questions(questions)

    # Show collected answers
    print("\n--- Collected Information ---")
    for question, answer in answers.items():
        print(f"Q: {question}")
        print(f"A: {answer}")

    # Chat a bit
    print("\n--- Starting Conversation ---")
    response = agent.chat("Tell me an interesting fact.", session_id)
    print(f"Agent: {response}\n")

    response = agent.chat("That's cool! Tell me more.", session_id)
    print(f"Agent: {response}\n")


def example_custom_questions():
    """
    Example 2: Using custom questions for specific use case
    """
    print("\n" + "="*60)
    print("Example 2: Custom Questions (Customer Support)")
    print("="*60 + "\n")

    agent = MCPConversationalAgent()

    # Customer support questions
    support_questions = [
        "What is your account email?",
        "What product are you having issues with?",
        "Can you describe the problem you're experiencing?",
        "Have you tried any troubleshooting steps?"
    ]

    session_id = str(uuid.uuid4())
    answers = agent.ask_initial_questions(support_questions)

    print("\n--- Support Ticket Created ---")
    print(f"Session: {session_id}")
    print(f"Customer: {answers.get(support_questions[0], 'N/A')}")
    print(f"Product: {answers.get(support_questions[1], 'N/A')}")
    print(f"Issue: {answers.get(support_questions[2], 'N/A')}")


def example_programmatic_conversation():
    """
    Example 3: Programmatic conversation without user input
    """
    print("\n" + "="*60)
    print("Example 3: Programmatic Conversation")
    print("="*60 + "\n")

    agent = MCPConversationalAgent()
    session_id = str(uuid.uuid4())

    # Simulate a conversation
    messages = [
        "Hello! I'm interested in learning about AI.",
        "What are some good resources for beginners?",
        "Thanks! Can you explain what neural networks are?",
        "That's helpful. How long does it take to learn?"
    ]

    for msg in messages:
        print(f"\nUser: {msg}")
        response = agent.chat(msg, session_id)
        print(f"Agent: {response}")

    print(f"\n--- Conversation Stats ---")
    print(f"Session ID: {session_id}")
    print(f"Total messages: {len(agent.conversation_history)}")
    print(f"User profile: {agent.user_profile}")


def example_semantic_search():
    """
    Example 4: Demonstrating semantic search capability
    """
    print("\n" + "="*60)
    print("Example 4: Semantic Search")
    print("="*60 + "\n")

    agent = MCPConversationalAgent()

    # Create some conversations first
    sessions = []

    # Conversation 1: Machine Learning
    session_1 = str(uuid.uuid4())
    sessions.append(session_1)
    agent.chat("I want to learn about machine learning algorithms.", session_1)
    agent.chat("Tell me about neural networks and deep learning.", session_1)
    print("✓ Created ML conversation")

    # Conversation 2: Web Development
    session_2 = str(uuid.uuid4())
    sessions.append(session_2)
    agent.chat("How do I build a website with React?", session_2)
    agent.chat("What about backend APIs with Node.js?", session_2)
    print("✓ Created web dev conversation")

    # Conversation 3: Data Science
    session_3 = str(uuid.uuid4())
    sessions.append(session_3)
    agent.chat("I'm interested in data analysis and visualization.", session_3)
    agent.chat("What tools should I use for data science?", session_3)
    print("✓ Created data science conversation")

    # Now search
    print("\n--- Searching for similar conversations ---\n")

    queries = [
        "neural networks and AI",
        "building web applications",
        "analyzing data"
    ]

    for query in queries:
        print(f"Query: '{query}'")
        results = agent.search_similar_conversations(query, top_k=2)

        if results:
            print("Top matches:")
            for i, result in enumerate(results, 1):
                print(f"  {i}. Score: {result['score']:.3f}")
                print(f"     Session: {result['session_id']}")
                print(f"     Snippet: {result['snippet'][:100]}...")
        print()


def example_aws_lambda_simulation():
    """
    Example 5: Simulating AWS Lambda invocations
    """
    print("\n" + "="*60)
    print("Example 5: Lambda-Style Invocations")
    print("="*60 + "\n")

    from aws_config import LambdaHandler

    handler = LambdaHandler()

    # Simulate init event
    init_event = {
        "action": "init",
        "session_id": "lambda-test-123"
    }

    print("Simulating Lambda Init Event:")
    print(f"Event: {init_event}")
    result = handler.handler(init_event, None)
    print(f"Result: {result}\n")

    # Simulate chat event
    chat_event = {
        "action": "chat",
        "session_id": "lambda-test-123",
        "message": "Hello from Lambda!"
    }

    print("Simulating Lambda Chat Event:")
    print(f"Event: {chat_event}")
    result = handler.handler(chat_event, None)
    print(f"Result: {result}\n")


def example_error_handling():
    """
    Example 6: Error handling and recovery
    """
    print("\n" + "="*60)
    print("Example 6: Error Handling")
    print("="*60 + "\n")

    # Try with invalid API key to demonstrate error handling
    try:
        agent = MCPConversationalAgent(
            api_key="invalid-key-for-testing"
        )
        agent.chat("This should fail gracefully")
    except Exception as e:
        print(f"✓ Error caught and handled: {type(e).__name__}")

    print("\nAgent handles errors gracefully and provides feedback to users.")


def main():
    """
    Run all examples
    """
    print("\n" + "="*60)
    print("MCP Conversational Agent - Example Usage")
    print("="*60)

    examples = [
        ("Basic Usage", example_basic_usage),
        ("Custom Questions", example_custom_questions),
        ("Programmatic Conversation", example_programmatic_conversation),
        ("Semantic Search", example_semantic_search),
        ("Lambda Simulation", example_aws_lambda_simulation),
        ("Error Handling", example_error_handling)
    ]

    print("\nAvailable examples:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"{i}. {name}")

    print("\nChoose an example to run (1-{}) or 'all':".format(len(examples)))
    choice = input("> ").strip().lower()

    if choice == 'all':
        for name, func in examples:
            try:
                func()
            except Exception as e:
                print(f"\n⚠ Example failed: {e}")
    elif choice.isdigit() and 1 <= int(choice) <= len(examples):
        try:
            examples[int(choice) - 1][1]()
        except Exception as e:
            print(f"\n⚠ Example failed: {e}")
    else:
        print("Invalid choice")


if __name__ == "__main__":
    # Note: Make sure you have set up your AWS credentials and API keys
    # before running these examples

    # Check for required environment variables
    required_vars = ['AWS_REGION']
    missing_vars = [var for var in required_vars if not os.getenv(var)]

    if missing_vars:
        print(f"\n⚠ Warning: Missing environment variables: {', '.join(missing_vars)}")
        print("Set them in your .env file or environment\n")

    try:
        main()
    except KeyboardInterrupt:
        print("\n\nExamples interrupted by user")
    except Exception as e:
        print(f"\n⚠ Error: {e}")
        import traceback
        traceback.print_exc()
