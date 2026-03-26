import pytest
import json
from unittest.mock import Mock, patch
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

class TestDocumentClassifier:
    """Test cases for document classifier Lambda function"""
    
    @patch('boto3.client')
    def test_document_classification_success(self, mock_boto_client):
        """Test successful document classification"""
        
        # Import after patching
        from lambda_functions.document_classifier.lambda_function import lambda_handler
        
        # Mock AWS clients
        mock_rekognition = Mock()
        mock_s3 = Mock()
        
        mock_boto_client.side_effect = lambda service, **kwargs: {
            'rekognition': mock_rekognition,
            's3': mock_s3
        }[service]
        
        # Mock Rekognition responses
        mock_rekognition.detect_moderation_labels.return_value = {
            'ModerationLabels': []  # No inappropriate content
        }
        
        mock_rekognition.detect_labels.return_value = {
            'Labels': [
                {'Name': 'Document', 'Confidence': 95.0},
                {'Name': 'Prescription', 'Confidence': 85.0}
            ]
        }
        
        # Test event
        event = {
            'bucket': 'test-bucket',
            'key': 'test-document.pdf'
        }
        
        result = lambda_handler(event, {})
        
        assert result['isSafe'] is True
        assert result['documentType'] == 'prescription'
        assert 'documentId' in result
        
        # Verify S3 tagging was called
        mock_s3.put_object_tagging.assert_called_once()
    
    @patch('boto3.client')
    def test_document_rejection_unsafe(self, mock_boto_client):
        """Test document rejection for unsafe content"""
        
        from lambda_functions.document_classifier.lambda_function import lambda_handler
        
        mock_rekognition = Mock()
        mock_s3 = Mock()
        
        mock_boto_client.side_effect = lambda service, **kwargs: {
            'rekognition': mock_rekognition,
            's3': mock_s3
        }[service]
        
        # Mock unsafe content detection
        mock_rekognition.detect_moderation_labels.return_value = {
            'ModerationLabels': [
                {'Name': 'Explicit Nudity', 'Confidence': 95.0}
            ]
        }
        
        event = {
            'bucket': 'test-bucket',
            'key': 'unsafe-document.pdf'
        }
        
        result = lambda_handler(event, {})
        
        assert result['isSafe'] is False
        assert 'rejectionReason' in result

class TestTextExtraction:
    """Test cases for text extraction Lambda function"""
    
    @patch('boto3.client')
    @patch.dict(os.environ, {'PROCESSED_BUCKET': 'processed-bucket', 'KMS_KEY_ID': 'test-key'})
    def test_text_extraction_success(self, mock_boto_client):
        """Test successful text extraction"""
        
        from lambda_functions.text_extraction.lambda_function import lambda_handler
        
        mock_textract = Mock()
        mock_s3 = Mock()
        
        mock_boto_client.side_effect = lambda service, **kwargs: {
            'textract': mock_textract,
            's3': mock_s3
        }[service]
        
        # Mock Textract response
        mock_textract.detect_document_text.return_value = {
            'Blocks': [
                {
                    'BlockType': 'LINE',
                    'Text': 'Patient Name: John Doe',
                    'Confidence': 95.0
                },
                {
                    'BlockType': 'LINE', 
                    'Text': 'Medication: Aspirin 100mg',
                    'Confidence': 90.0
                }
            ]
        }
        
        event = {
            'documentId': 'test-doc-123',
            'bucket': 'test-bucket',
            'key': 'test-document.pdf',
            'documentType': 'prescription'
        }
        
        result = lambda_handler(event, {})
        
        assert result['extractionComplete'] is True
        assert 'Patient Name: John Doe' in result['extractedText']
        assert 'Medication: Aspirin 100mg' in result['extractedText']
        
        # Verify S3 put_object was called
        mock_s3.put_object.assert_called_once()

class TestDataValidation:
    """Test cases for data validation Lambda function"""
    
    @patch('boto3.resource')
    @patch.dict(os.environ, {'DYNAMODB_TABLE': 'test-table'})
    def test_data_validation_success(self, mock_boto_resource):
        """Test successful data validation"""
        
        from lambda_functions.data_validation.lambda_function import lambda_handler
        
        # Mock DynamoDB
        mock_table = Mock()
        mock_dynamodb = Mock()
        mock_dynamodb.Table.return_value = mock_table
        mock_boto_resource.return_value = mock_dynamodb
        
        event = {
            'documentId': 'test-doc-123',
            'extractedText': 'Patient Name: John Doe\nMedication: Aspirin 100mg\nDose: Take daily',
            'formData': {'patient_name': 'John Doe', 'medication': 'Aspirin'},
            'documentType': 'prescription'
        }
        
        result = lambda_handler(event, {})
        
        assert result['processingComplete'] is True
        assert 'validationResults' in result
        assert result['validationResults']['isValid'] is True
        
        # Verify DynamoDB put_item was called
        mock_table.put_item.assert_called_once()
    
    @patch('boto3.resource')
    @patch.dict(os.environ, {'DYNAMODB_TABLE': 'test-table'})
    def test_phi_detection(self, mock_boto_resource):
        """Test PHI detection in extracted text"""
        
        from lambda_functions.data_validation.lambda_function import lambda_handler
        
        mock_table = Mock()
        mock_dynamodb = Mock()
        mock_dynamodb.Table.return_value = mock_table
        mock_boto_resource.return_value = mock_dynamodb
        
        # Text containing PHI
        text_with_phi = """
        Patient: John Doe
        SSN: 123-45-6789
        Phone: 555-123-4567
        Email: john.doe@email.com
        DOB: 01/15/1980
        """
        
        event = {
            'documentId': 'test-doc-123',
            'extractedText': text_with_phi,
            'formData': {},
            'documentType': 'medical_form'
        }
        
        result = lambda_handler(event, {})
        
        assert len(result['phiDetected']) > 0
        
        # Check for detected PHI types
        phi_types = [phi['type'] for phi in result['phiDetected']]
        assert 'ssn' in phi_types
        assert 'phone' in phi_types
        assert 'email' in phi_types