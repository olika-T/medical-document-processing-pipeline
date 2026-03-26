import json
import boto3
import os
import logging
import uuid
from datetime import datetime

logger = logging.getLogger()
logger.setLevel(logging.INFO)

rekognition = boto3.client('rekognition')
s3 = boto3.client('s3')

def lambda_handler(event, context):
    """Enhanced document classifier with safety features"""
    try:
        bucket = event.get('bucket') or event.get('Records', [{}])[0].get('s3', {}).get('bucket', {}).get('name')
        key = event.get('key') or event.get('Records', [{}])[0].get('s3', {}).get('object', {}).get('key')
        
        if not bucket or not key:
            raise ValueError("Missing S3 bucket or key information")
        
        document_id = str(uuid.uuid4())
        
        logger.info(json.dumps({
            'event': 'document_classification_start',
            'document_id': document_id,
            'timestamp': datetime.utcnow().isoformat(),
            'bucket': bucket,
            'key_hash': hash(key)
        }))
        
        # Content moderation check
        moderation_response = rekognition.detect_moderation_labels(
            Image={'S3Object': {'Bucket': bucket, 'Name': key}},
            MinConfidence=50
        )
        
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
        
        # Document type detection
        label_response = rekognition.detect_labels(
            Image={'S3Object': {'Bucket': bucket, 'Name': key}},
            MaxLabels=10,
            MinConfidence=70
        )
        
        labels = [label['Name'].lower() for label in label_response.get('Labels', [])]
        document_type = 'medical_document'
        
        if any(term in labels for term in ['prescription', 'medicine', 'pharmacy']):
            document_type = 'prescription'
        elif any(term in labels for term in ['insurance', 'card']):
            document_type = 'insurance_card'
        elif any(term in labels for term in ['report', 'laboratory', 'test']):
            document_type = 'lab_report'
        elif any(term in labels for term in ['form', 'document']):
            document_type = 'medical_form'
        
        # Tag S3 object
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
            'event': 'document_classified',
            'document_id': document_id,
            'document_type': document_type
        }))
        
        return {
            'documentId': document_id,
            'documentType': document_type,
            'isSafe': True,
            'bucket': bucket,
            'key': key,
            'labels': labels
        }
        
    except Exception as e:
        logger.error(json.dumps({
            'event': 'classification_error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }))
        raise