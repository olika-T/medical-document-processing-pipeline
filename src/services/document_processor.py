import boto3
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Main service for processing medical documents"""
    
    def __init__(self, region_name: str = 'us-east-1'):
        self.stepfunctions = boto3.client('stepfunctions', region_name=region_name)
        self.s3 = boto3.client('s3', region_name=region_name)
        
    def process_document(self, bucket: str, key: str, state_machine_arn: str) -> Dict[str, Any]:
        """
        Start document processing workflow
        
        Args:
            bucket: S3 bucket name
            key: S3 object key
            state_machine_arn: Step Functions state machine ARN
            
        Returns:
            Execution details
        """
        try:
            execution_input = {
                'bucket': bucket,
                'key': key,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            response = self.stepfunctions.start_execution(
                stateMachineArn=state_machine_arn,
                name=f"doc-processing-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}",
                input=json.dumps(execution_input)
            )
            
            logger.info(f"Started processing for {bucket}/{key}")
            return {
                'executionArn': response['executionArn'],
                'startDate': response['startDate'].isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to start processing: {str(e)}")
            raise
    
    def get_execution_status(self, execution_arn: str) -> Dict[str, Any]:
        """Get the status of a Step Functions execution"""
        try:
            response = self.stepfunctions.describe_execution(executionArn=execution_arn)
            
            return {
                'status': response['status'],
                'startDate': response['startDate'].isoformat(),
                'stopDate': response.get('stopDate', '').isoformat() if response.get('stopDate') else None,
                'input': json.loads(response['input']),
                'output': json.loads(response.get('output', '{}'))
            }
            
        except Exception as e:
            logger.error(f"Failed to get execution status: {str(e)}")
            raise
    
    def upload_document(self, file_content: bytes, bucket: str, key: str, 
                       kms_key_id: Optional[str] = None) -> bool:
        """
        Upload document to S3 with encryption
        
        Args:
            file_content: Document content as bytes
            bucket: S3 bucket name
            key: S3 object key
            kms_key_id: KMS key ID for encryption
            
        Returns:
            Success status
        """
        try:
            put_args = {
                'Bucket': bucket,
                'Key': key,
                'Body': file_content,
                'ServerSideEncryption': 'aws:kms'
            }
            
            if kms_key_id:
                put_args['SSEKMSKeyId'] = kms_key_id
            
            self.s3.put_object(**put_args)
            logger.info(f"Uploaded document to {bucket}/{key}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to upload document: {str(e)}")
            return False