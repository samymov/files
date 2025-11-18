#!/bin/bash
# Setup script for AWS resources

set -e

echo "=================================================="
echo "MCP Conversational Agent - AWS Setup"
echo "=================================================="

AWS_REGION=${AWS_REGION:-us-east-1}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not installed${NC}"
    echo "Install it from: https://aws.amazon.com/cli/"
    exit 1
fi

echo -e "${GREEN}Step 1: Verifying AWS credentials...${NC}"

# Verify AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS credentials not configured${NC}"
    echo "Run 'aws configure' to set up your credentials"
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "${GREEN}✓ Connected to AWS Account: $ACCOUNT_ID${NC}"

echo -e "${GREEN}Step 2: Setting up Secrets Manager...${NC}"

# Check if Anthropic secret exists
echo "Checking for Anthropic API key secret..."
if aws secretsmanager describe-secret --secret-id anthropic-api-key --region $AWS_REGION &> /dev/null; then
    echo -e "${YELLOW}Anthropic API key secret already exists${NC}"
else
    echo "Creating Anthropic API key secret..."
    read -sp "Enter your Anthropic API key: " ANTHROPIC_KEY
    echo ""

    aws secretsmanager create-secret \
        --name anthropic-api-key \
        --secret-string "{\"api_key\":\"$ANTHROPIC_KEY\"}" \
        --region $AWS_REGION

    echo -e "${GREEN}✓ Anthropic API key stored${NC}"
fi

# Check if Pinecone secret exists
echo "Checking for Pinecone API key secret..."
if aws secretsmanager describe-secret --secret-id pinecone-api-key --region $AWS_REGION &> /dev/null; then
    echo -e "${YELLOW}Pinecone API key secret already exists${NC}"
else
    echo "Creating Pinecone API key secret..."
    read -sp "Enter your Pinecone API key: " PINECONE_KEY
    echo ""

    aws secretsmanager create-secret \
        --name pinecone-api-key \
        --secret-string "{\"api_key\":\"$PINECONE_KEY\"}" \
        --region $AWS_REGION

    echo -e "${GREEN}✓ Pinecone API key stored${NC}"
fi

echo -e "${GREEN}Step 3: Creating IAM role for Lambda...${NC}"

ROLE_NAME="mcp-conversational-agent-role"

# Check if role exists
if aws iam get-role --role-name $ROLE_NAME &> /dev/null; then
    echo -e "${YELLOW}IAM role already exists${NC}"
else
    # Create trust policy
    cat > trust-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

    # Create role
    aws iam create-role \
        --role-name $ROLE_NAME \
        --assume-role-policy-document file://trust-policy.json

    # Attach basic Lambda execution policy
    aws iam attach-role-policy \
        --role-name $ROLE_NAME \
        --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

    # Create and attach custom policy for Secrets Manager
    cat > secrets-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": [
        "arn:aws:secretsmanager:$AWS_REGION:$ACCOUNT_ID:secret:anthropic-api-key*",
        "arn:aws:secretsmanager:$AWS_REGION:$ACCOUNT_ID:secret:pinecone-api-key*"
      ]
    }
  ]
}
EOF

    aws iam put-role-policy \
        --role-name $ROLE_NAME \
        --policy-name SecretsManagerAccess \
        --policy-document file://secrets-policy.json

    # Clean up policy files
    rm -f trust-policy.json secrets-policy.json

    echo -e "${GREEN}✓ IAM role created${NC}"

    # Wait for role to be available
    echo "Waiting for IAM role to be available..."
    sleep 10
fi

ROLE_ARN="arn:aws:iam::$ACCOUNT_ID:role/$ROLE_NAME"

echo ""
echo -e "${GREEN}=================================================="
echo "AWS Setup Complete!"
echo "=================================================="
echo -e "${NC}"
echo "Region: $AWS_REGION"
echo "Account ID: $ACCOUNT_ID"
echo "IAM Role ARN: $ROLE_ARN"
echo ""
echo "Secrets created:"
echo "  - anthropic-api-key"
echo "  - pinecone-api-key"
echo ""
echo "Next steps:"
echo "  1. Run ./deploy_lambda.sh to deploy the Lambda function"
echo "     export LAMBDA_ROLE_ARN='$ROLE_ARN'"
echo "     ./deploy_lambda.sh"
echo ""
echo "  2. Or run the agent locally:"
echo "     python mcp_conversational_agent.py"
echo ""
echo -e "${GREEN}Done!${NC}"
