# Deployment Guide

This guide provides step-by-step instructions for deploying the Medical Document Processing Pipeline to AWS.

## Prerequisites Checklist

- [ ] AWS Account with administrative access
- [ ] AWS CLI installed and configured
- [ ] Python 3.12+ installed
- [ ] Git installed
- [ ] Virtual environment created and activated

## Step 1: Environment Setup

### 1.1 Clone Repository and Setup Environment

```bash
# Clone the repository
git clone <repository-url>
cd medical-document-scanner

# Create and activate virtual environment
python -m venv venv

# Windows
venv\\Scripts\\activate

# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 1.2 Configure AWS CLI

```bash
aws configure
# Enter your Access Key ID
# Enter your Secret Access Key
# Default region: us-east-1 (or your preferred region)
# Default output format: json
```

### 1.3 Verify AWS Access

```bash
# Test AWS access
aws sts get-caller-identity

# Should return your account information
```

## Step 2: Infrastructure Deployment

### 2.1 Automated Deployment (Recommended)

```bash
# Run the deployment script
python infrastructure/scripts/deploy.py

# Optional: Specify custom stack name and region
python infrastructure/scripts/deploy.py my-medical-processor us-west-2
```

The script will:
- Deploy the CloudFormation stack
- Update your .env file with resource ARNs
- Deploy Lambda function code
- Provide next steps

### 2.2 Manual Deployment

If you prefer manual deployment:

```bash
# Deploy CloudFormation stack
aws cloudformation create-stack \\
    --stack-name medical-doc-processor \\
    --template-body file://infrastructure/cloudformation/medical-doc-processor.yaml \\
    --capabilities CAPABILITY_IAM \\
    --parameters ParameterKey=ProjectName,ParameterValue=medical-doc-processor

# Wait for completion
aws cloudformation wait stack-create-complete --stack-name medical-doc-processor

# Get stack outputs
aws cloudformation describe-stacks \\
    --stack-name medical-doc-processor \\
    --query 'Stacks[0].Outputs'
```

### 2.3 Update Environment Configuration

If using manual deployment, update your .env file:

```bash
# Get stack outputs
RAW_BUCKET=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`RawBucketName`].OutputValue' --output text)
PROCESSED_BUCKET=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`ProcessedBucketName`].OutputValue' --output text)
DYNAMODB_TABLE=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`DynamoDBTableName`].OutputValue' --output text)
KMS_KEY=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`KMSKeyId`].OutputValue' --output text)
STATE_MACHINE=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`StateMachineArn`].OutputValue' --output text)

# Update .env file
echo "S3_RAW_BUCKET=$RAW_BUCKET" >> .env
echo "S3_PROCESSED_BUCKET=$PROCESSED_BUCKET" >> .env
echo "DYNAMODB_TABLE=$DYNAMODB_TABLE" >> .env
echo "KMS_KEY_ID=$KMS_KEY" >> .env
echo "STEP_FUNCTIONS_ARN=$STATE_MACHINE" >> .env
```

## Step 3: HIPAA Compliance Setup

### 3.1 Sign AWS Business Associate Agreement

1. Navigate to AWS Console > AWS Artifact
2. Search for "Business Associate Agreement"
3. Download and review the BAA
4. Accept the agreement
5. This enables HIPAA-eligible service usage

### 3.2 Verify Encryption Settings

```bash
# Verify S3 bucket encryption
aws s3api get-bucket-encryption --bucket $RAW_BUCKET

# Verify DynamoDB encryption
aws dynamodb describe-table --table-name $DYNAMODB_TABLE --query 'Table.SSEDescription'
```

## Step 4: Lambda Function Deployment

### 4.1 Package and Deploy Functions

```bash
# Create deployment packages for each function
cd src/lambda_functions

# Document Classifier
cd document_classifier
zip -r ../../../document-classifier.zip .
aws lambda update-function-code \\
    --function-name medical-doc-processor-document-classifier \\
    --zip-file fileb://../../../document-classifier.zip

# Text Extraction
cd ../text_extraction
zip -r ../../../text-extraction.zip .
aws lambda update-function-code \\
    --function-name medical-doc-processor-text-extraction \\
    --zip-file fileb://../../../text-extraction.zip

# Data Validation
cd ../data_validation
zip -r ../../../data-validation.zip .
aws lambda update-function-code \\
    --function-name medical-doc-processor-data-validation \\
    --zip-file fileb://../../../data-validation.zip

cd ../../..
```

### 4.2 Update Function Environment Variables

```bash
# Update environment variables for all functions
aws lambda update-function-configuration \\
    --function-name medical-doc-processor-document-classifier \\
    --environment Variables="{KMS_KEY_ID=$KMS_KEY,DYNAMODB_TABLE=$DYNAMODB_TABLE}"

aws lambda update-function-configuration \\
    --function-name medical-doc-processor-text-extraction \\
    --environment Variables="{KMS_KEY_ID=$KMS_KEY,PROCESSED_BUCKET=$PROCESSED_BUCKET}"

aws lambda update-function-configuration \\
    --function-name medical-doc-processor-data-validation \\
    --environment Variables="{DYNAMODB_TABLE=$DYNAMODB_TABLE}"
```

## Step 5: Testing the Deployment

### 5.1 Run Unit Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest --cov=src tests/
```

### 5.2 Integration Test

```bash
# Upload a test document
aws s3 cp test-document.pdf s3://$RAW_BUCKET/test-documents/

# Monitor Step Functions execution
aws stepfunctions list-executions --state-machine-arn $STATE_MACHINE

# Check processing results
aws dynamodb scan --table-name $DYNAMODB_TABLE --max-items 5
```

### 5.3 Verify Logs

```bash
# Check Lambda function logs
aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/medical-doc-processor"

# View recent logs
aws logs filter-log-events \\
    --log-group-name "/aws/lambda/medical-doc-processor-document-classifier" \\
    --start-time $(date -d '1 hour ago' +%s)000
```

## Step 6: Production Configuration

### 6.1 Set Up Monitoring

```bash
# Create CloudWatch alarms for Lambda errors
aws cloudwatch put-metric-alarm \\
    --alarm-name "medical-doc-processor-errors" \\
    --alarm-description "Lambda function errors" \\
    --metric-name Errors \\
    --namespace AWS/Lambda \\
    --statistic Sum \\
    --period 300 \\
    --threshold 1 \\
    --comparison-operator GreaterThanOrEqualToThreshold \\
    --evaluation-periods 1
```

### 6.2 Configure Backup and Retention

```bash
# Enable DynamoDB point-in-time recovery (already enabled in template)
aws dynamodb describe-continuous-backups --table-name $DYNAMODB_TABLE

# Set up S3 lifecycle policies (already configured in template)
aws s3api get-bucket-lifecycle-configuration --bucket $RAW_BUCKET
```

### 6.3 Security Hardening

```bash
# Verify IAM roles have minimal permissions
aws iam get-role-policy --role-name medical-doc-processor-LambdaExecutionRole-* --policy-name DocumentProcessingPolicy

# Check S3 bucket public access settings
aws s3api get-public-access-block --bucket $RAW_BUCKET
```

## Step 7: Operational Procedures

### 7.1 Document Processing Workflow

1. Upload document to raw S3 bucket
2. S3 event triggers Step Functions execution
3. Monitor execution in Step Functions console
4. Check results in DynamoDB and processed S3 bucket

### 7.2 Monitoring and Alerting

- **CloudWatch Logs**: Monitor Lambda function execution
- **Step Functions Console**: Track workflow executions
- **DynamoDB Console**: View processing metadata
- **CloudWatch Alarms**: Get notified of errors

### 7.3 Backup and Recovery

- **S3**: Versioning enabled, lifecycle policies configured
- **DynamoDB**: Point-in-time recovery enabled
- **Lambda**: Code stored in version control

## Troubleshooting

### Common Issues

1. **Permission Errors**
   ```bash
   # Check IAM role permissions
   aws iam simulate-principal-policy \\
       --policy-source-arn arn:aws:iam::ACCOUNT:role/ROLE-NAME \\
       --action-names s3:GetObject \\
       --resource-arns arn:aws:s3:::BUCKET-NAME/*
   ```

2. **Lambda Timeout**
   ```bash
   # Increase timeout for text extraction
   aws lambda update-function-configuration \\
       --function-name medical-doc-processor-text-extraction \\
       --timeout 300
   ```

3. **KMS Access Issues**
   ```bash
   # Verify KMS key policy
   aws kms get-key-policy --key-id $KMS_KEY --policy-name default
   ```

### Rollback Procedure

```bash
# Rollback CloudFormation stack
aws cloudformation cancel-update-stack --stack-name medical-doc-processor

# Or delete and redeploy
aws cloudformation delete-stack --stack-name medical-doc-processor
aws cloudformation wait stack-delete-complete --stack-name medical-doc-processor
```

## Next Steps

1. **Production Readiness**
   - Set up proper monitoring and alerting
   - Configure backup and disaster recovery
   - Implement proper access controls

2. **Integration**
   - Integrate with existing healthcare systems
   - Set up API Gateway for external access
   - Implement user authentication

3. **Compliance**
   - Conduct security audit
   - Document compliance procedures
   - Train staff on HIPAA requirements

## Support

For issues and questions:
1. Check CloudWatch Logs for error details
2. Review AWS service limits and quotas
3. Consult AWS documentation for service-specific issues
4. Contact AWS Support for infrastructure problems