import json
import boto3
import os
import logging
import re
from datetime import datetime
from decimal import Decimal

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource('dynamodb')

def lambda_handler(event, context):
    """Validate extracted medical data and store metadata"""
    try:
        document_id = event.get('documentId')
        extracted_text = event.get('extractedText', '')
        form_data = event.get('formData', {})
        document_type = event.get('documentType', 'medical_document')
        
        if not document_id:
            raise ValueError("Missing document ID")
        
        logger.info(json.dumps({
            'event': 'data_validation_start',
            'document_id': document_id,
            'document_type': document_type,
            'timestamp': datetime.utcnow().isoformat()
        }))
        
        # Perform validation based on document type
        validation_results = validate_medical_data(extracted_text, form_data, document_type)
        
        # Check for PHI (Personal Health Information)
        phi_detected = detect_phi(extracted_text)
        
        # Store metadata in DynamoDB
        table_name = os.environ.get('DYNAMODB_TABLE')
        if table_name:
            table = dynamodb.Table(table_name)
            
            metadata_item = {
                'documentId': document_id,
                'documentType': document_type,
                'processingTimestamp': datetime.utcnow().isoformat(),
                'validationResults': validation_results,
                'phiDetected': phi_detected,
                'textLength': len(extracted_text),
                'formFieldCount': len(form_data),
                'processingStatus': 'completed' if validation_results['isValid'] else 'validation_failed'
            }
            
            # Convert floats to Decimal for DynamoDB
            metadata_item = convert_floats_to_decimal(metadata_item)
            
            table.put_item(Item=metadata_item)
        
        logger.info(json.dumps({
            'event': 'data_validation_complete',
            'document_id': document_id,
            'is_valid': validation_results['isValid'],
            'phi_detected': len(phi_detected) > 0
        }))
        
        return {
            'documentId': document_id,
            'validationResults': validation_results,
            'phiDetected': phi_detected,
            'processingComplete': True,
            'metadata': metadata_item
        }
        
    except Exception as e:
        logger.error(json.dumps({
            'event': 'data_validation_error',
            'document_id': event.get('documentId'),
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }))
        raise

def validate_medical_data(text, form_data, document_type):
    """Validate medical data based on document type"""
    validation_results = {
        'isValid': True,
        'errors': [],
        'warnings': [],
        'confidence': 0.0
    }
    
    # Basic text validation
    if not text or len(text.strip()) < 10:
        validation_results['errors'].append('Insufficient text content')
        validation_results['isValid'] = False
    
    # Document type specific validation
    if document_type == 'prescription':
        validation_results.update(validate_prescription(text, form_data))
    elif document_type == 'insurance_card':
        validation_results.update(validate_insurance_card(text, form_data))
    elif document_type == 'lab_report':
        validation_results.update(validate_lab_report(text, form_data))
    
    # Calculate overall confidence
    error_count = len(validation_results['errors'])
    warning_count = len(validation_results['warnings'])
    validation_results['confidence'] = max(0, 1.0 - (error_count * 0.3) - (warning_count * 0.1))
    
    return validation_results

def validate_prescription(text, form_data):
    """Validate prescription-specific data"""
    results = {'errors': [], 'warnings': []}
    
    # Check for required prescription elements
    required_patterns = {
        'medication': r'\b(mg|ml|tablet|capsule|dose)\b',
        'prescriber': r'\b(dr|doctor|md|physician)\b',
        'date': r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b'
    }
    
    for element, pattern in required_patterns.items():
        if not re.search(pattern, text, re.IGNORECASE):
            results['warnings'].append(f'Missing or unclear {element} information')
    
    return results

def validate_insurance_card(text, form_data):
    """Validate insurance card data"""
    results = {'errors': [], 'warnings': []}
    
    # Check for insurance-specific patterns
    if not re.search(r'\b\d{9,}\b', text):  # Member ID pattern
        results['warnings'].append('No member ID detected')
    
    if not re.search(r'\b(insurance|health|medical)\b', text, re.IGNORECASE):
        results['warnings'].append('Document may not be an insurance card')
    
    return results

def validate_lab_report(text, form_data):
    """Validate lab report data"""
    results = {'errors': [], 'warnings': []}
    
    # Check for lab-specific patterns
    lab_patterns = [
        r'\b(normal|abnormal|high|low)\b',
        r'\b\d+\.?\d*\s*(mg/dl|mmol/l|%)\b',
        r'\b(test|result|value)\b'
    ]
    
    pattern_matches = sum(1 for pattern in lab_patterns if re.search(pattern, text, re.IGNORECASE))
    
    if pattern_matches < 2:
        results['warnings'].append('Limited lab report indicators detected')
    
    return results

def detect_phi(text):
    """Detect potential Personal Health Information"""
    phi_patterns = {
        'ssn': r'\b\d{3}-?\d{2}-?\d{4}\b',
        'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
        'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'date_of_birth': r'\b(dob|birth|born).*?\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b'
    }
    
    detected_phi = []
    for phi_type, pattern in phi_patterns.items():
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            detected_phi.append({
                'type': phi_type,
                'count': len(matches)
            })
    
    return detected_phi

def convert_floats_to_decimal(obj):
    """Convert float values to Decimal for DynamoDB compatibility"""
    if isinstance(obj, float):
        return Decimal(str(obj))
    elif isinstance(obj, dict):
        return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_floats_to_decimal(item) for item in obj]
    return obj