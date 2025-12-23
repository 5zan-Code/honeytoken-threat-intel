#!/bin/bash
# Quick setup script for Honeytoken Threat Intelligence System

set -e

echo "🍯 Honeytoken Threat Intelligence System - Quick Setup"
echo "======================================================="
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."

if ! command -v terraform &> /dev/null; then
    echo "❌ Terraform not found. Please install: https://www.terraform.io/downloads"
    exit 1
fi

if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI not found. Please install: https://aws.amazon.com/cli/"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.11+"
    exit 1
fi

echo "✅ All prerequisites found"
echo ""

# Check AWS credentials
echo "🔐 Checking AWS credentials..."
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS credentials not configured. Run: aws configure"
    exit 1
fi

AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region)
echo "✅ AWS Account: $AWS_ACCOUNT"
echo "✅ AWS Region: ${AWS_REGION:-us-east-1}"
echo ""

# Prompt for email
read -p "📧 Enter your email address for alerts: " ALERT_EMAIL

if [[ ! "$ALERT_EMAIL" =~ ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$ ]]; then
    echo "❌ Invalid email address"
    exit 1
fi

# Prompt for environment
read -p "🏗️  Enter environment name (dev/staging/prod) [dev]: " ENVIRONMENT
ENVIRONMENT=${ENVIRONMENT:-dev}

# Create terraform.tfvars
echo ""
echo "📝 Creating terraform configuration..."
cd terraform

cat > terraform.tfvars <<EOF
aws_region   = "${AWS_REGION:-us-east-1}"
environment  = "$ENVIRONMENT"
alert_email  = "$ALERT_EMAIL"
canary_access_key_id = ""  # Will be auto-generated
EOF

echo "✅ Configuration created: terraform/terraform.tfvars"
echo ""

# Initialize Terraform
echo "🔧 Initializing Terraform..."
terraform init
echo ""

# Plan deployment
echo "📊 Planning infrastructure deployment..."
terraform plan -out=tfplan
echo ""

# Confirm deployment
read -p "🚀 Deploy infrastructure? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    echo "Deployment cancelled"
    exit 0
fi

# Apply Terraform
echo ""
echo "🚀 Deploying infrastructure (this may take 5-7 minutes)..."
terraform apply tfplan
echo ""

# Get outputs
echo "✅ Deployment complete!"
echo ""
echo "📋 NEXT STEPS:"
echo "============="
echo ""
echo "1. Check your email ($ALERT_EMAIL) and confirm the SNS subscription"
echo ""
echo "2. Get your canary credentials:"
echo "   cd terraform"
echo "   terraform output -raw canary_access_key_id_generated"
echo "   terraform output -raw canary_secret_access_key"
echo ""
echo "3. Test the system:"
echo "   cd ../scripts"
echo "   python3 test_honeytoken.py \\"
echo "     \$(cd ../terraform && terraform output -raw canary_access_key_id_generated) \\"
echo "     \$(cd ../terraform && terraform output -raw canary_secret_access_key)"
echo ""
echo "4. View the complete README:"
echo "   cat ../README.md"
echo ""
echo "🎉 Honeytoken system is ready!"
echo ""
