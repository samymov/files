#!/usr/bin/env python3
"""
AWS Configuration utilities for MCP Conversational Agent
Handles AWS credentials, secrets, and resource setup
"""

import os
import json
import boto3
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class AWSConfig:
    """
    Manages AWS configuration and resource initialization for the conversational agent.
    """

    def __init__(self, region: str = 'us-east-1'):
        """
        Initialize AWS configuration.

        Args:
            region: AWS region to use
        """
        self.region = region
        self.secrets_client = boto3.client('secretsmanager', region_name=region)

    def get_secret(self, secret_name: str) -> Dict:
        """
        Retrieve a secret from AWS Secrets Manager.

        Args:
            secret_name: Name of the secret

        Returns:
            Dict: Secret data
        """
        try:
            response = self.secrets_client.get_secret_value(SecretId=secret_name)
            return json.loads(response['SecretString'])
        except Exception as e:
            logger.error(f"Failed to retrieve secret '{secret_name}': {e}")
            raise

    def create_secret(self, secret_name: str, secret_data: Dict) -> bool:
        """
        Create a new secret in AWS Secrets Manager.

        Args:
            secret_name: Name for the secret
            secret_data: Dictionary of secret key-value pairs

        Returns:
            bool: True if successful
        """
        try:
            self.secrets_client.create_secret(
                Name=secret_name,
                SecretString=json.dumps(secret_data)
            )
            logger.info(f"Secret '{secret_name}' created successfully")
            return True
        except self.secrets_client.exceptions.ResourceExistsException:
            logger.warning(f"Secret '{secret_name}' already exists")
            return False
        except Exception as e:
            logger.error(f"Failed to create secret '{secret_name}': {e}")
            raise

    def setup_secrets(self):
        """
        Interactive setup for AWS Secrets Manager.
        Prompts user to create necessary secrets if they don't exist.
        """
        print("\n=== AWS Secrets Setup ===\n")

        # Anthropic API Key
        try:
            self.get_secret('anthropic-api-key')
            print("✓ Anthropic API key found in Secrets Manager")
        except:
            print("✗ Anthropic API key not found")
            api_key = input("Enter your Anthropic API key: ").strip()
            if api_key:
                self.create_secret('anthropic-api-key', {'api_key': api_key})
                print("✓ Anthropic API key stored in Secrets Manager")

        # Pinecone API Key
        try:
            self.get_secret('pinecone-api-key')
            print("✓ Pinecone API key found in Secrets Manager")
        except:
            print("✗ Pinecone API key not found")
            api_key = input("Enter your Pinecone API key: ").strip()
            if api_key:
                self.create_secret('pinecone-api-key', {'api_key': api_key})
                print("✓ Pinecone API key stored in Secrets Manager")

        print("\nSecrets setup complete!\n")


class LambdaHandler:
    """
    AWS Lambda handler for the conversational agent.
    Use this to deploy the agent as a Lambda function.
    """

    def __init__(self):
        """Initialize the Lambda handler."""
        from mcp_conversational_agent import MCPConversationalAgent

        self.agent = None

    def handler(self, event: Dict, context) -> Dict:
        """
        Lambda function handler.

        Args:
            event: Lambda event data
            context: Lambda context

        Returns:
            Dict: Response data
        """
        try:
            # Initialize agent if not already done
            if self.agent is None:
                from mcp_conversational_agent import MCPConversationalAgent

                aws_region = os.getenv('AWS_REGION', 'us-east-1')
                self.agent = MCPConversationalAgent(aws_region=aws_region)

            # Extract parameters from event
            action = event.get('action', 'chat')
            session_id = event.get('session_id')
            user_message = event.get('message')

            if action == 'init':
                # Initialize new conversation with questions
                questions = event.get('questions', [
                    "What is your name?",
                    "What brings you here today?",
                    "What are your main interests or hobbies?",
                    "Is there anything specific you'd like help with?"
                ])

                # In Lambda, we can't use interactive input, so questions
                # should be handled by the client application
                return {
                    'statusCode': 200,
                    'body': json.dumps({
                        'questions': questions,
                        'session_id': session_id
                    })
                }

            elif action == 'chat':
                # Continue conversation
                if not user_message:
                    return {
                        'statusCode': 400,
                        'body': json.dumps({'error': 'Message is required'})
                    }

                response = self.agent.chat(user_message, session_id)

                return {
                    'statusCode': 200,
                    'body': json.dumps({
                        'response': response,
                        'session_id': session_id
                    })
                }

            elif action == 'search':
                # Search similar conversations
                query = event.get('query')
                if not query:
                    return {
                        'statusCode': 400,
                        'body': json.dumps({'error': 'Query is required'})
                    }

                results = self.agent.search_similar_conversations(query)

                return {
                    'statusCode': 200,
                    'body': json.dumps({
                        'results': results
                    })
                }

            else:
                return {
                    'statusCode': 400,
                    'body': json.dumps({'error': f'Unknown action: {action}'})
                }

        except Exception as e:
            logger.error(f"Lambda handler error: {e}")
            return {
                'statusCode': 500,
                'body': json.dumps({'error': str(e)})
            }


# Lambda function entry point
lambda_handler_instance = LambdaHandler()


def lambda_handler(event, context):
    """
    AWS Lambda entry point.

    Usage in Lambda:
    - Handler: aws_config.lambda_handler
    - Runtime: Python 3.11+
    - Environment variables:
        - AWS_REGION: AWS region (default: us-east-1)
        - PINECONE_INDEX_NAME: Pinecone index name (default: mcp-conversations)

    Example event structure:
    {
        "action": "chat",
        "session_id": "uuid-here",
        "message": "Hello, how are you?"
    }
    """
    return lambda_handler_instance.handler(event, context)


if __name__ == "__main__":
    # Setup script
    import sys

    region = os.getenv('AWS_REGION', 'us-east-1')
    config = AWSConfig(region=region)

    if len(sys.argv) > 1 and sys.argv[1] == 'setup':
        config.setup_secrets()
    else:
        print("Usage: python aws_config.py setup")
        print("This will interactively set up AWS Secrets Manager with your API keys.")
