import pytest
import boto3
import json
from moto import mock_stepfunctions, mock_s3, mock_kms
from src.services.document_processor import DocumentProcessor

@mock_stepfunctions
@mock_s3
@mock_kms
class TestDocumentProcessor:
    """Test cases for DocumentProcessor service"""
    
    def setup_method(self):
        """Set up test environment"""
        self.processor = DocumentProcessor(region_name='us-east-1')
        
        # Create mock S3 bucket
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='test-bucket')
        
        # Create mock Step Functions state machine
        stepfunctions = boto3.client('stepfunctions', region_name='us-east-1')
        
        definition = {
            "Comment": "Test state machine",
            "StartAt": "Pass",
            "States": {
                "Pass": {"Type": "Pass", "End": True}
            }
        }
        
        # Create IAM role for state machine (mocked)
        iam = boto3.client('iam', region_name='us-east-1')
        assume_role_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"Service": "states.amazonaws.com"},
                    "Action": "sts:AssumeRole"
                }
            ]
        }
        
        try:
            iam.create_role(
                RoleName='test-stepfunctions-role',
                AssumeRolePolicyDocument=json.dumps(assume_role_policy)
            )
        except:
            pass  # Role might already exist in mock
        
        self.state_machine = stepfunctions.create_state_machine(
            name='test-state-machine',
            definition=json.dumps(definition),
            roleArn='arn:aws:iam::123456789012:role/test-stepfunctions-role'
        )
    
    def test_upload_document(self):
        """Test document upload functionality"""
        content = b"Test document content"
        bucket = "test-bucket"
        key = "test-document.pdf"
        
        result = self.processor.upload_document(content, bucket, key)
        
        assert result is True
        
        # Verify document was uploaded
        s3 = boto3.client('s3', region_name='us-east-1')
        response = s3.get_object(Bucket=bucket, Key=key)
        assert response['Body'].read() == content
    
    def test_process_document(self):
        """Test document processing workflow initiation"""
        bucket = "test-bucket"
        key = "test-document.pdf"
        state_machine_arn = self.state_machine['stateMachineArn']
        
        result = self.processor.process_document(bucket, key, state_machine_arn)
        
        assert 'executionArn' in result
        assert 'startDate' in result
    
    def test_get_execution_status(self):
        """Test execution status retrieval"""
        # Start an execution first
        bucket = "test-bucket"
        key = "test-document.pdf"
        state_machine_arn = self.state_machine['stateMachineArn']
        
        execution = self.processor.process_document(bucket, key, state_machine_arn)
        execution_arn = execution['executionArn']
        
        # Get status
        status = self.processor.get_execution_status(execution_arn)
        
        assert 'status' in status
        assert 'startDate' in status
        assert 'input' in status