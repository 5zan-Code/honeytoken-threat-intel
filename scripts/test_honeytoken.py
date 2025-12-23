#!/usr/bin/env python3
"""
Test script to verify honeytoken system is working
Simulates an attacker trying to use the canary credentials
"""

import boto3
import sys
import os
from datetime import datetime

def test_honeytoken(access_key_id: str, secret_access_key: str):
    """
    Test the honeytoken by attempting to use the canary credentials
    This should fail but trigger the detection system
    """
    print("🧪 Testing Honeytoken Threat Intelligence System")
    print("=" * 60)
    print(f"Test Time: {datetime.now().isoformat()}")
    print(f"Access Key: {access_key_id}")
    print()
    
    # Create boto3 session with canary credentials
    session = boto3.Session(
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name='us-east-1'
    )
    
    test_results = []
    
    # Test 1: Try to list S3 buckets
    print("Test 1: Attempting to list S3 buckets...")
    try:
        s3 = session.client('s3')
        response = s3.list_buckets()
        print("❌ UNEXPECTED: S3 list succeeded (credentials have permissions!)")
        test_results.append(False)
    except Exception as e:
        print(f"✅ EXPECTED: S3 list failed - {str(e)[:100]}")
        test_results.append(True)
    
    print()
    
    # Test 2: Try to list EC2 instances
    print("Test 2: Attempting to list EC2 instances...")
    try:
        ec2 = session.client('ec2')
        response = ec2.describe_instances()
        print("❌ UNEXPECTED: EC2 describe succeeded (credentials have permissions!)")
        test_results.append(False)
    except Exception as e:
        print(f"✅ EXPECTED: EC2 describe failed - {str(e)[:100]}")
        test_results.append(True)
    
    print()
    
    # Test 3: Try to get caller identity
    print("Test 3: Attempting to get caller identity...")
    try:
        sts = session.client('sts')
        response = sts.get_caller_identity()
        print(f"ℹ️  Identity retrieved: {response['Arn']}")
        test_results.append(True)
    except Exception as e:
        print(f"⚠️  STS call failed - {str(e)[:100]}")
        test_results.append(True)
    
    print()
    print("=" * 60)
    print("🎯 Test Results:")
    print(f"   Tests Passed: {sum(test_results)}/{len(test_results)}")
    print()
    print("📊 Expected Outcomes:")
    print("   1. All API calls should fail or be denied")
    print("   2. CloudTrail logs the API calls")
    print("   3. EventBridge triggers Lambda within 30-60 seconds")
    print("   4. You receive an email alert")
    print("   5. Your IP is added to WAF blocklist")
    print()
    print("⏱️  Wait 1-2 minutes, then check:")
    print("   - Your email for alert")
    print("   - DynamoDB table for threat log")
    print("   - WAF IP Set for your IP address")
    print("   - Lambda CloudWatch logs")
    print()
    
    return all(test_results)


def get_canary_credentials_from_terraform():
    """
    Try to get canary credentials from Terraform outputs
    """
    import subprocess
    import json
    
    try:
        # Change to terraform directory
        terraform_dir = os.path.join(os.path.dirname(__file__), '..', 'terraform')
        
        # Get access key
        result = subprocess.run(
            ['terraform', 'output', '-raw', 'canary_access_key_id_generated'],
            cwd=terraform_dir,
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            access_key_id = result.stdout.strip()
            
            # Get secret key
            result = subprocess.run(
                ['terraform', 'output', '-raw', 'canary_secret_access_key'],
                cwd=terraform_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                secret_access_key = result.stdout.strip()
                return access_key_id, secret_access_key
    except Exception as e:
        print(f"Could not retrieve credentials from Terraform: {e}")
    
    return None, None


if __name__ == "__main__":
    print()
    print("🍯 Honeytoken System Test Script")
    print("=" * 60)
    print()
    
    # Try to get credentials from command line
    if len(sys.argv) == 3:
        access_key = sys.argv[1]
        secret_key = sys.argv[2]
    else:
        # Try to get from Terraform
        print("Attempting to retrieve canary credentials from Terraform...")
        access_key, secret_key = get_canary_credentials_from_terraform()
        
        if not access_key:
            print()
            print("❌ Could not retrieve credentials automatically")
            print()
            print("Usage:")
            print(f"  {sys.argv[0]} <ACCESS_KEY_ID> <SECRET_ACCESS_KEY>")
            print()
            print("Or run from terraform directory:")
            print("  cd ../terraform")
            print("  python3 ../scripts/test_honeytoken.py \\")
            print("    $(terraform output -raw canary_access_key_id_generated) \\")
            print("    $(terraform output -raw canary_secret_access_key)")
            print()
            sys.exit(1)
    
    # Run the test
    success = test_honeytoken(access_key, secret_key)
    
    sys.exit(0 if success else 1)
