import boto3
import base64
import logging
from typing import Union, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)

class EncryptionManager:
    """Handle encryption/decryption for sensitive medical data"""
    
    def __init__(self, kms_key_id: str, region_name: str = 'us-east-1'):
        self.kms = boto3.client('kms', region_name=region_name)
        self.kms_key_id = kms_key_id
    
    def encrypt_data(self, plaintext: Union[str, bytes]) -> Dict[str, str]:
        """
        Encrypt data using AWS KMS
        
        Args:
            plaintext: Data to encrypt
            
        Returns:
            Dictionary with encrypted data and metadata
        """
        try:
            if isinstance(plaintext, str):
                plaintext = plaintext.encode('utf-8')
            
            response = self.kms.encrypt(
                KeyId=self.kms_key_id,
                Plaintext=plaintext
            )
            
            encrypted_data = base64.b64encode(response['CiphertextBlob']).decode('utf-8')
            
            return {
                'encrypted_data': encrypted_data,
                'key_id': response['KeyId'],
                'encryption_algorithm': response.get('EncryptionAlgorithm', 'SYMMETRIC_DEFAULT')
            }
            
        except Exception as e:
            logger.error(f"Encryption failed: {str(e)}")
            raise
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """
        Decrypt data using AWS KMS
        
        Args:
            encrypted_data: Base64 encoded encrypted data
            
        Returns:
            Decrypted plaintext
        """
        try:
            ciphertext_blob = base64.b64decode(encrypted_data.encode('utf-8'))
            
            response = self.kms.decrypt(CiphertextBlob=ciphertext_blob)
            
            return response['Plaintext'].decode('utf-8')
            
        except Exception as e:
            logger.error(f"Decryption failed: {str(e)}")
            raise
    
    def generate_data_key(self) -> Dict[str, str]:
        """Generate a data encryption key"""
        try:
            response = self.kms.generate_data_key(
                KeyId=self.kms_key_id,
                KeySpec='AES_256'
            )
            
            return {
                'plaintext_key': base64.b64encode(response['Plaintext']).decode('utf-8'),
                'encrypted_key': base64.b64encode(response['CiphertextBlob']).decode('utf-8')
            }
            
        except Exception as e:
            logger.error(f"Data key generation failed: {str(e)}")
            raise

class LocalEncryption:
    """Local encryption utilities for additional security layers"""
    
    @staticmethod
    def generate_key_from_password(password: str, salt: bytes = None) -> bytes:
        """Generate encryption key from password"""
        if salt is None:
            salt = b'medical_doc_salt'  # In production, use random salt
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))
    
    @staticmethod
    def encrypt_local(data: str, key: bytes) -> str:
        """Encrypt data locally using Fernet"""
        f = Fernet(key)
        encrypted_data = f.encrypt(data.encode())
        return base64.b64encode(encrypted_data).decode()
    
    @staticmethod
    def decrypt_local(encrypted_data: str, key: bytes) -> str:
        """Decrypt data locally using Fernet"""
        f = Fernet(key)
        decoded_data = base64.b64decode(encrypted_data.encode())
        decrypted_data = f.decrypt(decoded_data)
        return decrypted_data.decode()