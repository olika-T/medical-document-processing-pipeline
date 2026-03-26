# Medical Document Processing Pipeline

A HIPAA-compliant serverless medical document processing system built on AWS that automatically classifies, extracts text from, and validates medical documents while maintaining strict security and audit requirements.

## 🏗️ Architecture

The system uses a serverless architecture with the following AWS services:

- **S3**: Encrypted storage for raw and processed documents
- **Lambda**: Document processing functions (classification, text extraction, validation)
- **Step Functions**: Orchestrates the document processing workflow
- **Textract**: Extracts text and form data from documents
- **Rekognition**: Content moderation and document classification
- **DynamoDB**: Stores document metadata and processing results
- **KMS**: Encryption key management for HIPAA compliance

## 🔒 HIPAA Compliance Features

- End-to-end encryption using AWS KMS
- Comprehensive audit logging
- PHI detection and handling
- Content moderation for inappropriate material
- Secure data storage with versioning and lifecycle policies
- Business Associate Agreement (BAA) support

## 📋 Prerequisites

- AWS Account with appropriate permissions
- Python 3.12+
- AWS CLI configured
- Git

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/olika-T/medical-document-processing-pipeline.git
cd medical-document-processing-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\\Scripts\\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your AWS region and preferences
```

### 3. Deploy Infrastructure

```bash
# Deploy using the deployment script
python infrastructure/scripts/deploy.py

# Or deploy manually with AWS CLI
aws cloudformation create-stack \\
    --stack-name medical-doc-processor \\
    --template-body file://infrastructure/cloudformation/medical-doc-processor.yaml \\
    --capabilities CAPABILITY_IAM
```

### 4. Sign AWS BAA

1. Go to AWS Console > AWS Artifact
2. Download and review the Business Associate Agreement
3. Accept the agreement for HIPAA compliance

## 📁 Project Structure

```
medical-document-processing-pipeline/
├── src/
│   ├── lambda_functions/          # Lambda function code
│   │   ├── document_classifier/   # Document classification and safety checks
│   │   ├── text_extraction/       # Text extraction using Textract
│   │   └── data_validation/       # Data validation and PHI detection
│   ├── services/                  # Business logic services
│   └── utils/                     # Utility functions (encryption, logging)
├── infrastructure/
│   ├── cloudformation/            # CloudFormation templates
│   └── scripts/                   # Deployment scripts
├── config/                        # Configuration files
├── tests/                         # Test cases
└── requirements.txt               # Python dependencies
```

## 🔧 Usage

### Processing a Document

1. **Upload Document**: Upload a medical document to the raw S3 bucket
2. **Automatic Processing**: The system automatically:
   - Classifies the document type
   - Performs content moderation
   - Extracts text and form data
   - Validates the extracted data
   - Detects PHI (Personal Health Information)
   - Stores metadata in DynamoDB

### Using the Document Processor Service

```python
from src.services.document_processor import DocumentProcessor
from config.settings import settings

processor = DocumentProcessor()

# Upload a document
with open('medical_document.pdf', 'rb') as f:
    success = processor.upload_document(
        file_content=f.read(),
        bucket=settings.s3_raw_bucket,
        key='documents/medical_document.pdf',
        kms_key_id=settings.kms_key_id
    )

# Start processing
if success:
    execution = processor.process_document(
        bucket=settings.s3_raw_bucket,
        key='documents/medical_document.pdf',
        state_machine_arn=settings.step_functions_arn
    )
    
    # Check status
    status = processor.get_execution_status(execution['executionArn'])
    print(f"Processing status: {status['status']}")
```

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_document_processor.py

# Run with coverage
pytest --cov=src tests/
```

## 📊 Monitoring

### CloudWatch Logs
- Lambda function logs are automatically sent to CloudWatch
- HIPAA audit logs are structured for compliance reporting

### Step Functions Console
- Monitor document processing workflows
- View execution history and errors

### DynamoDB
- Query document metadata and processing results
- Track processing status and validation results

## 🔐 Security Considerations

### Encryption
- All data is encrypted at rest using AWS KMS
- S3 buckets use server-side encryption
- DynamoDB tables use encryption at rest

### Access Control
- IAM roles follow principle of least privilege
- Lambda functions have minimal required permissions
- S3 buckets block public access

### Audit Trail
- All document access is logged
- PHI access is specifically tracked
- Security events are monitored

## 📝 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `AWS_REGION` | AWS region for deployment | Yes |
| `S3_RAW_BUCKET` | S3 bucket for raw documents | Yes |
| `S3_PROCESSED_BUCKET` | S3 bucket for processed documents | Yes |
| `DYNAMODB_TABLE` | DynamoDB table name | Yes |
| `KMS_KEY_ID` | KMS key ID for encryption | Yes |
| `STEP_FUNCTIONS_ARN` | Step Functions state machine ARN | Yes |

### Processing Settings

- `MAX_FILE_SIZE_MB`: Maximum file size (default: 10MB)
- `SUPPORTED_FORMATS`: Supported file formats
- `ENABLE_PHI_DETECTION`: Enable PHI detection (default: true)
- `ENABLE_CONTENT_MODERATION`: Enable content moderation (default: true)

## 🚨 Troubleshooting

### Common Issues

1. **Lambda Timeout**: Increase timeout for text extraction function if processing large documents
2. **KMS Permissions**: Ensure Lambda execution role has KMS decrypt/encrypt permissions
3. **S3 Access**: Verify S3 bucket policies allow Lambda access

### Logs and Debugging

- Check CloudWatch Logs for Lambda function errors
- Monitor Step Functions execution for workflow issues
- Review DynamoDB items for processing status

## 📚 API Reference

### Document Processor Service

#### `upload_document(file_content, bucket, key, kms_key_id=None)`
Upload a document to S3 with encryption.

#### `process_document(bucket, key, state_machine_arn)`
Start the document processing workflow.

#### `get_execution_status(execution_arn)`
Get the status of a Step Functions execution.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🔒 Security Notes

- The `LocalEncryption` class in `src/utils/encryption.py` uses a hardcoded salt for demonstration purposes. In production, always use randomly generated salts stored securely.
- Never commit your `.env` file or any files containing real AWS credentials to version control.
- Review and customize IAM policies to match your organization's security requirements.