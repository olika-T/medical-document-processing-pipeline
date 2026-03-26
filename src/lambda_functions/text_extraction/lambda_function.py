import json
import boto3
import os
import logging
from datetime import datetime

logger = logging.getLogger()
logger.setLevel(logging.INFO)

textract = boto3.client('textract')
s3 = boto3.client('s3')

def lambda_handler(event, context):
    """Extract text from medical documents using Textract"""
    try:
        document_id = event.get('documentId')
        bucket = event.get('bucket')
        key = event.get('key')
        document_type = event.get('documentType', 'medical_document')
        
        if not all([document_id, bucket, key]):
            raise ValueError("Missing required parameters")
        
        logger.info(json.dumps({
            'event': 'text_extraction_start',
            'document_id': document_id,
            'document_type': document_type,
            'timestamp': datetime.utcnow().isoformat()
        }))
        
        # Choose Textract method based on document type
        if document_type in ['prescription', 'medical_form']:
            # Use AnalyzeDocument for forms and structured documents
            response = textract.analyze_document(
                Document={'S3Object': {'Bucket': bucket, 'Name': key}},
                FeatureTypes=['FORMS', 'TABLES']
            )
        else:
            # Use DetectDocumentText for simple text extraction
            response = textract.detect_document_text(
                Document={'S3Object': {'Bucket': bucket, 'Name': key}}
            )
        
        # Extract text content
        extracted_text = ""
        form_data = {}
        tables = []
        
        for block in response.get('Blocks', []):
            if block['BlockType'] == 'LINE':
                extracted_text += block.get('Text', '') + "\n"
            elif block['BlockType'] == 'KEY_VALUE_SET':
                # Extract form key-value pairs
                if 'KEY' in block.get('EntityTypes', []):
                    key_text = extract_text_from_block(block, response['Blocks'])
                    value_block = find_value_block(block, response['Blocks'])
                    if value_block:
                        value_text = extract_text_from_block(value_block, response['Blocks'])
                        form_data[key_text] = value_text
        
        # Save extracted data to processed bucket
        processed_bucket = os.environ.get('PROCESSED_BUCKET')
        if processed_bucket:
            processed_key = f"extracted/{document_id}.json"
            
            extraction_result = {
                'documentId': document_id,
                'documentType': document_type,
                'extractedText': extracted_text.strip(),
                'formData': form_data,
                'tables': tables,
                'extractionTimestamp': datetime.utcnow().isoformat(),
                'confidence': calculate_average_confidence(response.get('Blocks', []))
            }
            
            s3.put_object(
                Bucket=processed_bucket,
                Key=processed_key,
                Body=json.dumps(extraction_result, indent=2),
                ServerSideEncryption='aws:kms',
                SSEKMSKeyId=os.environ.get('KMS_KEY_ID')
            )
        
        logger.info(json.dumps({
            'event': 'text_extraction_complete',
            'document_id': document_id,
            'text_length': len(extracted_text),
            'form_fields': len(form_data)
        }))
        
        return {
            'documentId': document_id,
            'extractedText': extracted_text.strip(),
            'formData': form_data,
            'extractionComplete': True,
            'processedKey': processed_key if processed_bucket else None
        }
        
    except Exception as e:
        logger.error(json.dumps({
            'event': 'text_extraction_error',
            'document_id': event.get('documentId'),
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }))
        raise

def extract_text_from_block(block, all_blocks):
    """Extract text from a Textract block"""
    text = ""
    if 'Relationships' in block:
        for relationship in block['Relationships']:
            if relationship['Type'] == 'CHILD':
                for child_id in relationship['Ids']:
                    child_block = next((b for b in all_blocks if b['Id'] == child_id), None)
                    if child_block and child_block['BlockType'] == 'WORD':
                        text += child_block.get('Text', '') + " "
    return text.strip()

def find_value_block(key_block, all_blocks):
    """Find the corresponding value block for a key block"""
    if 'Relationships' in key_block:
        for relationship in key_block['Relationships']:
            if relationship['Type'] == 'VALUE':
                value_id = relationship['Ids'][0]
                return next((b for b in all_blocks if b['Id'] == value_id), None)
    return None

def calculate_average_confidence(blocks):
    """Calculate average confidence score"""
    confidences = [block.get('Confidence', 0) for block in blocks if 'Confidence' in block]
    return sum(confidences) / len(confidences) if confidences else 0