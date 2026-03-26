#!/usr/bin/env python3
"""
Deployment script for medical document processing infrastructure
"""

import boto3
import json
import time
import sys
import os
from pathlib import Path

def deploy_infrastructure(stack_name='medical-doc-processor', region='us-east-1'):
    """Deploy CloudFormation stack"""
    
    cloudformation = boto3.client('cloudformation', region_name=region)
    
    # Read template
    template_path = Path(__file__).parent.parent / 'cloudformation' / 'medical-doc-processor.yaml'
    
    with open(template_path, 'r') as f:
        template_body = f.read()
    
    try:
        print(f"Deploying stack: {stack_name}")
        
        # Check if stack exists
        try:
            cloudformation.describe_stacks(StackName=stack_name)
            stack_exists = True
        except cloudformation.exceptions.ClientError:
            stack_exists = False
        
        if stack_exists:
            print("Stack exists, updating...")
            response = cloudformation.update_stack(
                StackName=stack_name,
                TemplateBody=template_body,
                Capabilities=['CAPABILITY_IAM'],
                Parameters=[
                    {'ParameterKey': 'ProjectName', 'ParameterValue': stack_name}
                ]
            )
            waiter = cloudformation.get_waiter('stack_update_complete')
        else:
            print("Creating new stack...")
            response = cloudformation.create_stack(
                StackName=stack_name,
                TemplateBody=template_body,
                Capabilities=['CAPABILITY_IAM'],
                Parameters=[
                    {'ParameterKey': 'ProjectName', 'ParameterValue': stack_name}
                ]
            )
            waiter = cloudformation.get_waiter('stack_create_complete')
        
        print("Waiting for stack operation to complete...")
        waiter.wait(StackName=stack_name)
        
        # Get stack outputs
        response = cloudformation.describe_stacks(StackName=stack_name)
        outputs = response['Stacks'][0].get('Outputs', [])
        
        print("\nStack deployment completed successfully!")
        print("\nStack Outputs:")
        
        output_values = {}
        for output in outputs:
            key = output['OutputKey']
            value = output['OutputValue']
            output_values[key] = value
            print(f"  {key}: {value}")
        
        return output_values
        
    except Exception as e:
        print(f"Deployment failed: {str(e)}")
        return None

def update_env_file(outputs):
    """Update .env file with stack outputs"""
    
    env_path = Path(__file__).parent.parent.parent / '.env'
    
    # Read existing .env or create from template
    if env_path.exists():
        with open(env_path, 'r') as f:
            env_content = f.read()
    else:
        template_path = Path(__file__).parent.parent.parent / '.env.example'
        with open(template_path, 'r') as f:
            env_content = f.read()
    
    # Update values
    mappings = {
        'S3_RAW_BUCKET': outputs.get('RawBucketName', ''),
        'S3_PROCESSED_BUCKET': outputs.get('ProcessedBucketName', ''),
        'DYNAMODB_TABLE': outputs.get('DynamoDBTableName', ''),
        'KMS_KEY_ID': outputs.get('KMSKeyId', ''),
        'STEP_FUNCTIONS_ARN': outputs.get('StateMachineArn', '')
    }
    
    for key, value in mappings.items():
        if value:
            # Replace existing line or add new one
            if f'{key}=' in env_content:
                lines = env_content.split('\n')
                for i, line in enumerate(lines):
                    if line.startswith(f'{key}='):
                        lines[i] = f'{key}={value}'
                        break
                env_content = '\n'.join(lines)
            else:
                env_content += f'\n{key}={value}'
    
    # Write updated .env file
    with open(env_path, 'w') as f:
        f.write(env_content)
    
    print(f"\nUpdated .env file at: {env_path}")

def deploy_lambda_functions(outputs):
    """Deploy Lambda function code"""
    
    lambda_client = boto3.client('lambda')
    
    functions = [
        'document-classifier',
        'text-extraction', 
        'data-validation'
    ]
    
    for func_name in functions:
        try:
            function_name = f"{outputs.get('ProjectName', 'medical-doc-processor')}-{func_name}"
            
            # Read function code
            func_path = Path(__file__).parent.parent.parent / 'src' / 'lambda_functions' / func_name.replace('-', '_') / 'lambda_function.py'
            
            if func_path.exists():
                with open(func_path, 'r') as f:
                    code_content = f.read()
                
                # Update function code
                lambda_client.update_function_code(
                    FunctionName=function_name,
                    ZipFile=create_deployment_package(code_content)
                )
                
                print(f"Updated Lambda function: {function_name}")
            
        except Exception as e:
            print(f"Failed to update {func_name}: {str(e)}")

def create_deployment_package(code_content):
    """Create a simple deployment package"""
    import zipfile
    import io
    
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        zip_file.writestr('lambda_function.py', code_content)
    
    return zip_buffer.getvalue()

def main():
    """Main deployment function"""
    
    stack_name = sys.argv[1] if len(sys.argv) > 1 else 'medical-doc-processor'
    region = sys.argv[2] if len(sys.argv) > 2 else 'us-east-1'
    
    print("Starting deployment of medical document processing infrastructure...")
    
    # Deploy infrastructure
    outputs = deploy_infrastructure(stack_name, region)
    
    if outputs:
        # Update environment file
        update_env_file(outputs)
        
        # Deploy Lambda functions
        deploy_lambda_functions(outputs)
        
        print("\n✅ Deployment completed successfully!")
        print("\nNext steps:")
        print("1. Sign AWS Business Associate Agreement (BAA) in AWS Artifact")
        print("2. Test the system by uploading a document to the raw S3 bucket")
        print("3. Monitor processing in Step Functions console")
        
    else:
        print("\n❌ Deployment failed!")
        sys.exit(1)

if __name__ == '__main__':
    main()