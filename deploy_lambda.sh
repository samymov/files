#!/bin/bash
# Deployment script for AWS Lambda

set -e

echo "=================================================="
echo "MCP Conversational Agent - Lambda Deployment"
echo "=================================================="

# Configuration
FUNCTION_NAME="mcp-conversational-agent"
RUNTIME="python3.11"
HANDLER="aws_config.lambda_handler"
MEMORY_SIZE=512
TIMEOUT=60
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

# Check if required files exist
if [ ! -f "mcp_conversational_agent.py" ] || [ ! -f "aws_config.py" ] || [ ! -f "requirements.txt" ]; then
    echo -e "${RED}Error: Required files not found${NC}"
    echo "Make sure you're in the correct directory with all necessary files"
    exit 1
fi

# Check for IAM role ARN
if [ -z "$LAMBDA_ROLE_ARN" ]; then
    echo -e "${YELLOW}Warning: LAMBDA_ROLE_ARN environment variable not set${NC}"
    echo "Please provide your Lambda execution role ARN:"
    read -p "IAM Role ARN: " LAMBDA_ROLE_ARN

    if [ -z "$LAMBDA_ROLE_ARN" ]; then
        echo -e "${RED}Error: Role ARN is required${NC}"
        exit 1
    fi
fi

echo -e "${GREEN}Step 1: Creating deployment package...${NC}"

# Clean up previous builds
rm -rf package deployment.zip

# Create package directory
mkdir -p package

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt -t package/ --quiet

# Copy application files
echo "Copying application files..."
cp mcp_conversational_agent.py package/
cp aws_config.py package/

# Create zip file
echo "Creating deployment package..."
cd package
zip -r ../deployment.zip . -q
cd ..

echo -e "${GREEN}✓ Deployment package created${NC}"

echo -e "${GREEN}Step 2: Checking if function exists...${NC}"

# Check if function already exists
if aws lambda get-function --function-name $FUNCTION_NAME --region $AWS_REGION &> /dev/null; then
    echo -e "${YELLOW}Function exists. Updating...${NC}"

    # Update function code
    aws lambda update-function-code \
        --function-name $FUNCTION_NAME \
        --zip-file fileb://deployment.zip \
        --region $AWS_REGION

    # Update function configuration
    aws lambda update-function-configuration \
        --function-name $FUNCTION_NAME \
        --runtime $RUNTIME \
        --handler $HANDLER \
        --timeout $TIMEOUT \
        --memory-size $MEMORY_SIZE \
        --environment Variables="{AWS_REGION=$AWS_REGION,PINECONE_INDEX_NAME=mcp-conversations}" \
        --region $AWS_REGION

    echo -e "${GREEN}✓ Function updated successfully${NC}"
else
    echo "Creating new function..."

    # Create function
    aws lambda create-function \
        --function-name $FUNCTION_NAME \
        --runtime $RUNTIME \
        --role $LAMBDA_ROLE_ARN \
        --handler $HANDLER \
        --zip-file fileb://deployment.zip \
        --timeout $TIMEOUT \
        --memory-size $MEMORY_SIZE \
        --environment Variables="{AWS_REGION=$AWS_REGION,PINECONE_INDEX_NAME=mcp-conversations}" \
        --region $AWS_REGION

    echo -e "${GREEN}✓ Function created successfully${NC}"
fi

echo -e "${GREEN}Step 3: Testing deployment...${NC}"

# Test the function
cat > test_event.json << EOF
{
    "action": "init",
    "session_id": "test-deployment-$(date +%s)"
}
EOF

echo "Invoking Lambda function..."
aws lambda invoke \
    --function-name $FUNCTION_NAME \
    --payload file://test_event.json \
    --region $AWS_REGION \
    test_response.json

echo "Response:"
cat test_response.json
echo ""

# Clean up test files
rm -f test_event.json test_response.json

echo ""
echo -e "${GREEN}=================================================="
echo "Deployment Complete!"
echo "=================================================="
echo -e "${NC}"
echo "Function Name: $FUNCTION_NAME"
echo "Region: $AWS_REGION"
echo "Runtime: $RUNTIME"
echo ""
echo "To invoke the function:"
echo "  aws lambda invoke --function-name $FUNCTION_NAME --payload '{\"action\":\"chat\",\"session_id\":\"test\",\"message\":\"Hello\"}' response.json"
echo ""
echo "To view logs:"
echo "  aws logs tail /aws/lambda/$FUNCTION_NAME --follow --region $AWS_REGION"
echo ""

# Optional: Clean up package directory
read -p "Clean up build artifacts? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    rm -rf package deployment.zip
    echo -e "${GREEN}✓ Build artifacts cleaned up${NC}"
fi

echo -e "${GREEN}Done!${NC}"
