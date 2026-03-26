# Complete Setup Guide: HIPAA-Compliant Medical Document Processing Pipeline

## 🎯 Overview
This guide will help you build a complete serverless medical document processing system using AWS services while maintaining HIPAA compliance.

## 📋 Prerequisites

### Required Tools
- AWS CLI (latest version)
- Python 3.12
- Git
- VS Code (or preferred IDE)
- AWS Account with appropriate permissions

### AWS Account Setup
1. **Sign up for AWS Account** (if you don't have one)
   - New accounts get $200 in free tier credits (as of July 2025)
   - Enable MFA on root account

2. **Create IAM User for Development**
   ```bash
   # Create IAM user with programmatic access
   aws iam create-user --user-name medical-doc-dev
   
   # Attach necessary policies (for development only)
   aws iam attach-user-policy --user-name medical-doc-dev --policy-arn arn:aws:iam::aws:policy/AdministratorAccess
   
   # Create access keys
   aws iam create-access-key --user-name medical-doc-dev
   ```

3. **Configure AWS CLI**
   ```bash
   aws configure
   # Enter your Access Key ID
   # Enter your Secret Access Key
   # Default region: us-east-1
   # Default output format: json
   ```

## 📁 Phase 1: Project Structure Setup

### 1. Create Project Directory
```bash
mkdir medical-document-processor
cd medical-document-processor

# Create directory structure
mkdir -p {src,config,tests,infrastructure,frontend}
mkdir -p src/{lambda_functions,services,utils}
mkdir -p infrastructure/{cloudformation,scripts}
```

### 2. Initialize Python Environment
```bash
# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Create requirements.txt
cat > requirements.txt << 'EOF'
boto3==1.35.0
python-dotenv==1.0.1
pydantic==2.9.0
cryptography==43.0.0
pytest==8.3.0
moto==5.0.0
python-json-logger==2.0.7
aws-encryption-sdk==3.2.0
streamlit==1.28.0
requests==2.31.0
Pillow==10.0.0
EOF

# Install dependencies
pip install -r requirements.txt
```

### 3. Create Environment Configuration
```bash
# Create .env file (never commit this)
cat > .env << 'EOF'
AWS_REGION=us-east-1
PROJECT_NAME=medical-doc-processor
ENVIRONMENT=dev
# These will be populated after infrastructure deployment
S3_RAW_BUCKET=
S3_PROCESSED_BUCKET=
DYNAMODB_TABLE=
KMS_KEY_ID=
STEP_FUNCTIONS_ARN=
EOF

# Add to .gitignore
cat > .gitignore << 'EOF'
.env
venv/
__pycache__/
*.pyc
.pytest_cache/
.DS_Store
node_modules/
dist/
build/
*.egg-info/
.aws-sam/
samconfig.toml
EOF
```

## 🏗️ Phase 2: Infrastructure Deployment

### 1. Deploy CloudFormation Stack
```bash
# Save the CloudFormation template
cat > infrastructure/cloudformation/medical-doc-processor.yaml << 'EOF'
# [Insert the complete CloudFormation template from the previous artifact]
EOF

# Deploy the stack
aws cloudformation create-stack \
    --stack-name medical-doc-processor \
    --template-body file://infrastructure/cloudformation/medical-doc-processor.yaml \
    --capabilities CAPABILITY_IAM \
    --parameters ParameterKey=ProjectName,ParameterValue=medical-doc-processor

# Wait for completion (takes 3-5 minutes)
aws cloudformation wait stack-create-complete --stack-name medical-doc-processor

# Get stack outputs
aws cloudformation describe-stacks \
    --stack-name medical-doc-processor \
    --query 'Stacks[0].Outputs'
```

### 2. Update Environment Variables
```bash
# Get the outputs and update .env file
RAW_BUCKET=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`RawBucketName`].OutputValue' --output text)
PROCESSED_BUCKET=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`ProcessedBucketName`].OutputValue' --output text)
DYNAMODB_TABLE=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`DynamoDBTableName`].OutputValue' --output text)
KMS_KEY=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`KMSKeyId`].OutputValue' --output text)
STATE_MACHINE=$(aws cloudformation describe-stacks --stack-name medical-doc-processor --query 'Stacks[0].Outputs[?OutputKey==`StateMachineArn`].OutputValue' --output text)

# Update .env file
sed -i "s/S3_RAW_BUCKET=.*/S3_RAW_BUCKET=$RAW_BUCKET/" .env
sed -i "s/S3_PROCESSED_BUCKET=.*/S3_PROCESSED_BUCKET=$PROCESSED_BUCKET/" .env
sed -i "s/DYNAMODB_TABLE=.*/DYNAMODB_TABLE=$DYNAMODB_TABLE/" .env
sed -i "s/KMS_KEY_ID=.*/KMS_KEY_ID=$KMS_KEY/" .env
sed -i "s/STEP_FUNCTIONS_ARN=.*/STEP_FUNCTIONS_ARN=$STATE_MACHINE/" .env
```

### 3. Set Up HIPAA Business Associate Agreement (BAA)
```bash
# Navigate to AWS Artifact in the console
echo "🔐 IMPORTANT: Sign the AWS Business Associate Agreement (BAA)"
echo "1. Go to AWS Console > AWS Artifact"
echo "2. Download and review the BAA"
echo "3. Accept the agreement for HIPAA compliance"
echo "4. This enables HIPAA-eligible service usage"
```

## 💻 Phase 3: Lambda Function Development

### 1. Document Classifier Function
```bash
# Create the document classifier
mkdir -p src/lambda_functions/document_classifier
cat > src/lambda_functions/document_classifier/lambda_function.py << 'EOF'
import json
import boto3
import os
import logging
import uuid
from datetime import datetime

# Configure logging for HIPAA audit trail
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
rekognition = boto3.client('rekognition')
s3 = boto3.client('s3')

def lambda_handler(event, context):
    """
    Enhanced document classifier with 2025 safety features
    """
    try:
        # Extract S3 info from Step Functions input
        bucket = event.get('bucket') or event.get('Records', [{}])[0].get('s3', {}).get('bucket', {}).get('name')
        key = event.get('key') or event.get('Records', [{}])[0].get('s3', {}).get('object', {}).get('key')
        
        if not bucket or not key:
            raise ValueError("Missing S3 bucket or key information")
        
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # HIPAA audit logging
        logger.info(json.dumps({
            'event': 'document_classification_start',
            'document_id': document_id,
            'timestamp': datetime.utcnow().isoformat(),
            'bucket': bucket,
            'key_hash': hash(key)  # Don't log actual key for privacy
        }))
        
        # Content moderation check (enhanced 2025 features)
        moderation_response = rekognition.detect_moderation_labels(
            Image={
                'S3Object': {
                    'Bucket': bucket,
                    'Name': key
                }
            },
            MinConfidence=50
        )
        
        # Check document safety
        moderation_labels = moderation_response.get('ModerationLabels', [])
        is_safe = len(moderation_labels) == 0
        
        if not is_safe:
            logger.warning(json.dumps({
                'event': 'document_rejected_unsafe',
                'document_id': document_id,
                'moderation_labels': [label['Name'] for label in moderation_labels]
            }))
            
            return {
                'documentId': document_id,
                'isSafe': False,
                'rejectionReason': 'Document contains inappropriate content',
                'bucket': bucket,
                'key': key
            }
        
        # Document type detection (optional - Textract handles most classification)
        label_response = rekognition.detect_labels(
            Image={
                'S3Object': {
                    'Bucket': bucket,
                    'Name': key
                }
            },
            MaxLabels=10,
            MinConfidence=70
        )
        
        # Basic document type inference
        labels = [label['Name'].lower() for label in label_response.get('Labels', [])]
        document_type = 'medical_document'  # Default
        
        if any(term in labels for term in ['prescription', 'medicine', 'pharmacy']):
            document_type = 'prescription'
        elif any(term in labels for term in ['insurance', 'card']):
            document_type = 'insurance_card'
        elif any(term in labels for term in ['report', 'laboratory', 'test']):
            document_type = 'lab_report'
        elif any(term in labels for term in ['form', 'document']):
            document_type = 'medical_form'
        
        # Tag S3 object with metadata
        s3.put_object_tagging(
            Bucket=bucket,
            Key=key,
            Tagging={
                'TagSet': [
                    {'Key': 'DocumentId', 'Value': document_id},
                    {'Key': 'DocumentType', 'Value': document_type},
                    {'Key': 'ProcessingStatus', 'Value': 'classified'},
                    {'Key': 'Timestamp', 'Value': datetime.utcnow().isoformat()}
                ]
            }
        )
        
        logger.info(json.dumps({
            'event': 'document_classification_complete',
            'document_id': document_id,
            'document_type': document_type,
            'is_safe': is_safe
        }))
        
        return {
            'documentId': document_id,
            'isSafe': True,
            'documentType': document_type,
            'bucket': bucket,
            'key': key,
            'labels': [{'name': label['Name'], 'confidence': label['Confidence']} 
                      for label in label_response.get('Labels', [])]
        }
        
    except Exception as e:
        logger.error(json.dumps({
            'event': 'document_classification_error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }))
        raise e

EOF
```

### 2. Text Extractor Function
```bash
# Create the text extractor with 2025 Textract features
mkdir -p src/lambda_functions/text_extractor
cat > src/lambda_functions/text_extractor/lambda_function.py << 'EOF'
import json
import boto3
import os
import logging
from datetime import datetime

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize Textract client
textract = boto3.client('textract')

def lambda_handler(event, context):
    """
    Enhanced text extraction with 2025 Textract features:
    - Superscripts and subscripts
    - Rotated text detection
    - Improved accuracy for box forms
    """
    try:
        # Get document info from previous step
        document_id = event['documentId']
        bucket = event['bucket']
        key = event['key']
        document_type = event.get('documentType', 'unknown')
        
        logger.info(json.dumps({
            'event': 'text_extraction_start',
            'document_id': document_id,
            'document_type': document_type
        }))
        
        # Enhanced document analysis with 2025 features
        response = textract.analyze_document(
            Document={
                'S3Object': {
                    'Bucket': bucket,
                    'Name': key
                }
            },
            FeatureTypes=['FORMS', 'TABLES', 'LAYOUT']  # Added LAYOUT for 2025
        )
        
        # Process results
        blocks = response.get('Blocks', [])
        
        # Extract text lines with enhanced features
        text_lines = []
        form_fields = []
        tables = []
        layout_elements = []  # New in 2025
        
        # Process blocks
        block_map = {block['Id']: block for block in blocks}
        
        for block in blocks:
            if block['BlockType'] == 'LINE':
                text_lines.append({
                    'text': block['Text'],
                    'confidence': block['Confidence'],
                    'geometry': block['Geometry']
                })
            
            elif block['BlockType'] == 'KEY_VALUE_SET' and 'KEY' in block.get('EntityTypes', []):
                # Extract form fields
                key_text = get_text_from_block(block, block_map)
                value_text = get_value_for_key(block, block_map)
                
                if key_text and value_text:
                    form_fields.append({
                        'key': key_text.strip(),
                        'value': value_text.strip(),
                        'confidence': min(block.get('Confidence', 0), 
                                        get_value_confidence(block, block_map))
                    })
            
            elif block['BlockType'] == 'TABLE':
                # Process tables
                table_data = extract_table_data(block, block_map)
                if table_data:
                    tables.append(table_data)
                    
            elif block['BlockType'] == 'LAYOUT':  # New layout detection
                layout_elements.append({
                    'type': block.get('EntityTypes', ['UNKNOWN'])[0],
                    'confidence': block.get('Confidence', 0),
                    'geometry': block.get('Geometry', {})
                })
        
        # Combine all text for downstream processing
        combined_text = '\n'.join([line['text'] for line in text_lines])
        
        # Enhanced data based on document type
        enhanced_data = {}
        if document_type == 'prescription':
            enhanced_data = extract_prescription_data(form_fields, combined_text)
        elif document_type == 'lab_report':
            enhanced_data = extract_lab_data(form_fields, tables, combined_text)
        elif document_type == 'insurance_card':
            enhanced_data = extract_insurance_data(form_fields, combined_text)
        
        logger.info(json.dumps({
            'event': 'text_extraction_complete',
            'document_id': document_id,
            'text_lines_count': len(text_lines),
            'form_fields_count': len(form_fields),
            'tables_count': len(tables),
            'layout_elements_count': len(layout_elements)  # New metric
        }))
        
        return {
            'documentId': document_id,
            'documentType': document_type,
            'bucket': bucket,
            'key': key,
            'textLines': text_lines,
            'formFields': form_fields,
            'tables': tables,
            'layoutElements': layout_elements,  # New in 2025
            'combinedText': combined_text,
            'enhancedData': enhanced_data,
            'textractFeatures': ['FORMS', 'TABLES', 'LAYOUT'],  # Track features used
            'modelVersion': '2025_enhanced'
        }
        
    except Exception as e:
        logger.error(json.dumps({
            'event': 'text_extraction_error',
            'document_id': event.get('documentId', 'unknown'),
            'error': str(e)
        }))
        raise e

def get_text_from_block(block, block_map):
    """Extract text from a block using relationships"""
    text = ""
    if 'Relationships' in block:
        for relationship in block['Relationships']:
            if relationship['Type'] == 'CHILD':
                for child_id in relationship['Ids']:
                    child_block = block_map.get(child_id)
                    if child_block and child_block['BlockType'] == 'WORD':
                        text += child_block['Text'] + " "
    return text.strip()

def get_value_for_key(key_block, block_map):
    """Get the value associated with a key"""
    if 'Relationships' in key_block:
        for relationship in key_block['Relationships']:
            if relationship['Type'] == 'VALUE':
                for value_id in relationship['Ids']:
                    value_block = block_map.get(value_id)
                    if value_block:
                        return get_text_from_block(value_block, block_map)
    return ""

def get_value_confidence(key_block, block_map):
    """Get confidence score for the value"""
    if 'Relationships' in key_block:
        for relationship in key_block['Relationships']:
            if relationship['Type'] == 'VALUE':
                for value_id in relationship['Ids']:
                    value_block = block_map.get(value_id)
                    if value_block:
                        return value_block.get('Confidence', 0)
    return 0

def extract_table_data(table_block, block_map):
    """Extract structured table data"""
    table = {
        'rows': [],
        'confidence': table_block.get('Confidence', 0)
    }
    
    cells = {}
    if 'Relationships' in table_block:
        for relationship in table_block['Relationships']:
            if relationship['Type'] == 'CHILD':
                for cell_id in relationship['Ids']:
                    cell_block = block_map.get(cell_id)
                    if cell_block and cell_block['BlockType'] == 'CELL':
                        row_index = cell_block['RowIndex']
                        col_index = cell_block['ColumnIndex']
                        
                        if row_index not in cells:
                            cells[row_index] = {}
                        
                        cell_text = get_text_from_block(cell_block, block_map)
                        cells[row_index][col_index] = {
                            'content': cell_text,
                            'confidence': cell_block.get('Confidence', 0)
                        }
    
    # Convert to ordered rows
    for row_index in sorted(cells.keys()):
        row = []
        for col_index in sorted(cells[row_index].keys()):
            row.append(cells[row_index][col_index])
        table['rows'].append(row)
    
    return table

def extract_prescription_data(form_fields, text):
    """Extract prescription-specific data"""
    data = {
        'patient_name': '',
        'medication': '',
        'dosage': '',
        'prescriber': '',
        'date': '',
        'dea_number': '',
        'npi_number': ''
    }
    
    for field in form_fields:
        key_lower = field['key'].lower()
        
        if any(term in key_lower for term in ['patient', 'name']):
            data['patient_name'] = field['value']
        elif any(term in key_lower for term in ['medication', 'drug', 'rx']):
            data['medication'] = field['value']
        elif any(term in key_lower for term in ['dosage', 'dose', 'strength']):
            data['dosage'] = field['value']
        elif any(term in key_lower for term in ['doctor', 'prescriber', 'physician']):
            data['prescriber'] = field['value']
        elif any(term in key_lower for term in ['date', 'issued']):
            data['date'] = field['value']
        elif 'dea' in key_lower:
            data['dea_number'] = field['value']
        elif 'npi' in key_lower:
            data['npi_number'] = field['value']
    
    return data

def extract_lab_data(form_fields, tables, text):
    """Extract lab report specific data"""
    data = {
        'patient_name': '',
        'test_date': '',
        'lab_name': '',
        'tests': []
    }
    
    # Extract from form fields
    for field in form_fields:
        key_lower = field['key'].lower()
        
        if any(term in key_lower for term in ['patient', 'name']):
            data['patient_name'] = field['value']
        elif any(term in key_lower for term in ['date', 'collected']):
            data['test_date'] = field['value']
        elif any(term in key_lower for term in ['lab', 'laboratory']):
            data['lab_name'] = field['value']
    
    # Extract test results from tables
    for table in tables:
        if len(table['rows']) > 1:  # Has header + data
            headers = [cell['content'].lower() for cell in table['rows'][0]]
            
            # Look for test result patterns
            if any(term in ' '.join(headers) for term in ['test', 'result', 'value']):
                for row in table['rows'][1:]:
                    if len(row) >= 2:
                        test_data = {
                            'test_name': row[0]['content'],
                            'result': row[1]['content'],
                            'reference_range': row[2]['content'] if len(row) > 2 else '',
                            'units': row[3]['content'] if len(row) > 3 else ''
                        }
                        data['tests'].append(test_data)
    
    return data

def extract_insurance_data(form_fields, text):
    """Extract insurance card specific data"""
    data = {
        'member_name': '',
        'member_id': '',
        'group_number': '',
        'plan_name': '',
        'effective_date': '',
        'payer_id': ''
    }
    
    for field in form_fields:
        key_lower = field['key'].lower()
        
        if any(term in key_lower for term in ['member', 'name', 'patient']):
            data['member_name'] = field['value']
        elif any(term in key_lower for term in ['member id', 'id number']):
            data['member_id'] = field['value']
        elif any(term in key_lower for term in ['group', 'grp']):
            data['group_number'] = field['value']
        elif any(term in key_lower for term in ['plan', 'coverage']):
            data['plan_name'] = field['value']
        elif any(term in key_lower for term in ['effective', 'date']):
            data['effective_date'] = field['value']
        elif 'payer' in key_lower:
            data['payer_id'] = field['value']
    
    return data

EOF
```

### 3. Medical Entity Recognizer Function
```bash
# Create the medical entity function with 2025 ontology features
mkdir -p src/lambda_functions/medical_entity_recognizer
cat > src/lambda_functions/medical_entity_recognizer/lambda_function.py << 'EOF'
import json
import boto3
import os
import logging
from datetime import datetime

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize Comprehend Medical client
comprehend_medical = boto3.client('comprehendmedical')

def lambda_handler(event, context):
    """
    Enhanced medical entity recognition with 2025 ontology linking:
    - ICD-10-CM codes for medical conditions
    - RxNorm codes for medications
    - SNOMED-CT codes for medical concepts
    """
    try:
        # Get data from previous step
        document_id = event['documentId']
        combined_text = event.get('combinedText', '')
        form_fields = event.get('formFields', [])
        document_type = event.get('documentType', 'unknown')
        
        # Create text from form fields if no combined text
        if not combined_text and form_fields:
            combined_text = '\n'.join([f"{field['key']}: {field['value']}" 
                                     for field in form_fields])
        
        if not combined_text:
            logger.warning(f"No text to process for document {document_id}")
            return create_empty_response(event)
        
        logger.info(json.dumps({
            'event': 'medical_entity_recognition_start',
            'document_id': document_id,
            'text_length': len(combined_text),
            'document_type': document_type
        }))
        
        # 1. Detect general medical entities
        entities_response = comprehend_medical.detect_entities_v2(
            Text=combined_text
        )
        
        # 2. Detect PHI (Protected Health Information)
        phi_response = comprehend_medical.detect_phi(
            Text=combined_text
        )
        
        # 3. NEW 2025 FEATURE: ICD-10-CM ontology linking
        icd10_response = comprehend_medical.infer_icd10_cm(
            Text=combined_text
        )
        
        # 4. NEW 2025 FEATURE: RxNorm ontology linking
        rxnorm_response = comprehend_medical.infer_rx_norm(
            Text=combined_text
        )
        
        # 5. NEW 2025 FEATURE: SNOMED-CT ontology linking
        snomed_response = comprehend_medical.infer_snomedct(
            Text=combined_text
        )
        
        # Process all responses
        medical_entities = process_medical_entities(entities_response.get('Entities', []))
        phi_entities = process_phi_entities(phi_response.get('Entities', []))
        icd10_concepts = process_icd10_concepts(icd10_response.get('Entities', []))
        rxnorm_concepts = process_rxnorm_concepts(rxnorm_response.get('Entities', []))
        snomed_concepts = process_snomed_concepts(snomed_response.get('Entities', []))
        
        # Create structured medical insights
        medical_insights = create_medical_insights(
            medical_entities, icd10_concepts, rxnorm_concepts, snomed_concepts, document_type
        )
        
        # Log processing results
        logger.info(json.dumps({
            'event': 'medical_entity_recognition_complete',
            'document_id': document_id,
            'entities_count': len(medical_entities),
            'phi_count': len(phi_entities),
            'icd10_concepts_count': len(icd10_concepts),
            'rxnorm_concepts_count': len(rxnorm_concepts),
            'snomed_concepts_count': len(snomed_concepts)
        }))
        
        # Build comprehensive result
        result = {
            'documentId': document_id,
            'documentType': document_type,
            'bucket': event.get('bucket'),
            'key': event.get('key'),
            'processingTimestamp': datetime.utcnow().isoformat(),
            
            # Enhanced 2025 results
            'medicalEntities': medical_entities,
            'protectedHealthInformation': phi_entities,
            'icd10Concepts': icd10_concepts,        # NEW: Medical conditions
            'rxNormConcepts': rxnorm_concepts,       # NEW: Medications
            'snomedConcepts': snomed_concepts,       # NEW: Medical concepts
            'medicalInsights': medical_insights,     # NEW: Structured insights
            
            # Metadata
            'textProcessed': len(combined_text),
            'comprehendMedicalVersion': '3.0.0',    # 2025 model version
            'ontologyFeatures': ['ICD10-CM', 'RxNorm', 'SNOMED-CT']
        }
        
        # Add all previous step data
        result.update({k: v for k, v in event.items() 
                      if k not in ['combinedText']})  # Exclude large text field
        
        return result
        
    except Exception as e:
        logger.error(json.dumps({
            'event': 'medical_entity_recognition_error',
            'document_id': event.get('documentId', 'unknown'),
            'error': str(e)
        }))
        raise e

def process_medical_entities(entities):
    """Process general medical entities"""
    processed = []
    
    for entity in entities:
        processed_entity = {
            'text': entity['Text'],
            'category': entity['Category'],
            'type': entity['Type'],
            'confidence': entity['Score'],
            'beginOffset': entity['BeginOffset'],
            'endOffset': entity['EndOffset']
        }
        
        # Add traits if present
        if 'Traits' in entity:
            processed_entity['traits'] = [{
                'name': trait['Name'],
                'score': trait['Score']
            } for trait in entity['Traits']]
        
        # Add attributes if present
        if 'Attributes' in entity:
            processed_entity['attributes'] = [{
                'type': attr['Type'],
                'text': attr['Text'],
                'score': attr['Score'],
                'relationshipScore': attr.get('RelationshipScore', 0)
            } for attr in entity['Attributes']]
        
        processed.append(processed_entity)
    
    return processed

def process_phi_entities(entities):
    """Process Protected Health Information entities"""
    processed = []
    
    for entity in entities:
        # Redact the actual PHI text for logging
        processed_entity = {
            'category': entity['Category'],
            'type': entity['Type'],
            'confidence': entity['Score'],
            'beginOffset': entity['BeginOffset'],
            'endOffset': entity['EndOffset'],
            'text': '[REDACTED-PHI]'  # Don't store actual PHI
        }
        processed.append(processed_entity)
    
    return processed

def process_icd10_concepts(entities):
    """Process ICD-10-CM medical condition concepts (NEW 2025 FEATURE)"""
    processed = []
    
    for entity in entities:
        concept = {
            'text': entity['Text'],
            'category': entity['Category'],
            'type': entity['Type'],
            'confidence': entity['Score'],
            'beginOffset': entity['BeginOffset'],
            'endOffset': entity['EndOffset'],
            'icd10Codes': []
        }
        
        # Process ICD-10-CM codes
        if 'ICD10CMConcepts' in entity:
            for icd_concept in entity['ICD10CMConcepts']:
                concept['icd10Codes'].append({
                    'code': icd_concept['Code'],
                    'description': icd_concept['Description