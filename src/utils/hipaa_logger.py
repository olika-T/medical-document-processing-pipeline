import json
import logging
import boto3
from datetime import datetime
from typing import Dict, Any, Optional

class HIPAALogger:
    """HIPAA-compliant logging for audit trails"""
    
    def __init__(self, log_group_name: str = None, region_name: str = 'us-east-1'):
        self.logger = logging.getLogger('hipaa_audit')
        self.logger.setLevel(logging.INFO)
        
        # Configure CloudWatch logging if log group provided
        if log_group_name:
            self.cloudwatch = boto3.client('logs', region_name=region_name)
            self.log_group_name = log_group_name
        else:
            self.cloudwatch = None
    
    def log_access(self, user_id: str, resource: str, action: str, 
                   result: str = 'SUCCESS', additional_data: Dict[str, Any] = None):
        """Log access to PHI or medical data"""
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'ACCESS',
            'user_id': self._hash_identifier(user_id),
            'resource': resource,
            'action': action,
            'result': result,
            'additional_data': additional_data or {}
        }
        
        self._write_log(log_entry)
    
    def log_processing(self, document_id: str, processing_stage: str, 
                      status: str, metadata: Dict[str, Any] = None):
        """Log document processing events"""
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'PROCESSING',
            'document_id': document_id,
            'processing_stage': processing_stage,
            'status': status,
            'metadata': metadata or {}
        }
        
        self._write_log(log_entry)
    
    def log_security_event(self, event_type: str, severity: str, 
                          description: str, source_ip: str = None):
        """Log security-related events"""
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'SECURITY',
            'security_event_type': event_type,
            'severity': severity,
            'description': description,
            'source_ip': source_ip
        }
        
        self._write_log(log_entry)
    
    def log_phi_access(self, document_id: str, phi_types: list, 
                      access_reason: str, user_id: str):
        """Log access to Personal Health Information"""
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': 'PHI_ACCESS',
            'document_id': document_id,
            'phi_types': phi_types,
            'access_reason': access_reason,
            'user_id': self._hash_identifier(user_id)
        }
        
        self._write_log(log_entry)
    
    def _write_log(self, log_entry: Dict[str, Any]):
        """Write log entry to both local logger and CloudWatch"""
        log_message = json.dumps(log_entry)
        
        # Local logging
        self.logger.info(log_message)
        
        # CloudWatch logging
        if self.cloudwatch and self.log_group_name:
            try:
                self.cloudwatch.put_log_events(
                    logGroupName=self.log_group_name,
                    logStreamName=f"hipaa-audit-{datetime.utcnow().strftime('%Y-%m-%d')}",
                    logEvents=[
                        {
                            'timestamp': int(datetime.utcnow().timestamp() * 1000),
                            'message': log_message
                        }
                    ]
                )
            except Exception as e:
                self.logger.error(f"Failed to write to CloudWatch: {str(e)}")
    
    @staticmethod
    def _hash_identifier(identifier: str) -> str:
        """Hash sensitive identifiers for logging"""
        import hashlib
        return hashlib.sha256(identifier.encode()).hexdigest()[:16]