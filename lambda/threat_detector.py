"""
AWS Lambda Function: Honeytoken Threat Detector
Analyzes CloudTrail logs for canary IAM key usage and blocks attackers via AWS WAF
"""

import json
import boto3
import os
from datetime import datetime
from typing import Dict, Any, Optional
import logging

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# AWS Clients
dynamodb = boto3.resource('dynamodb')
wafv2 = boto3.client('wafv2')
sns = boto3.client('sns')

# Environment Variables
CANARY_ACCESS_KEY_ID = os.environ.get('CANARY_ACCESS_KEY_ID', '')
THREAT_LOG_TABLE = os.environ.get('THREAT_LOG_TABLE', '')
SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN', '')
WAF_IP_SET_NAME = os.environ.get('WAF_IP_SET_NAME', '')
WAF_IP_SET_ID = os.environ.get('WAF_IP_SET_ID', '')
WAF_SCOPE = os.environ.get('WAF_SCOPE', 'REGIONAL')  # REGIONAL or CLOUDFRONT


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main handler for CloudTrail events
    Triggered by EventBridge when CloudTrail logs are created
    """
    try:
        logger.info(f"Received event: {json.dumps(event)}")
        
        # Parse CloudTrail event
        if 'detail' in event:
            cloudtrail_event = event['detail']
        else:
            logger.warning("No CloudTrail detail found in event")
            return {'statusCode': 200, 'body': 'No CloudTrail event to process'}
        
        # Check if the canary key was used
        access_key_id = cloudtrail_event.get('userIdentity', {}).get('accessKeyId', '')
        
        if access_key_id != CANARY_ACCESS_KEY_ID:
            logger.info(f"Not a canary key. Ignoring. Key: {access_key_id}")
            return {'statusCode': 200, 'body': 'Not a honeytoken event'}
        
        # ALERT! Canary key detected
        logger.warning(f"🚨 HONEYTOKEN TRIGGERED! Canary key used: {access_key_id}")
        
        # Extract attacker information
        threat_data = extract_threat_data(cloudtrail_event)
        
        if not threat_data:
            logger.error("Failed to extract threat data")
            return {'statusCode': 500, 'body': 'Failed to extract threat data'}
        
        # Log the threat to DynamoDB
        log_threat(threat_data)
        
        # Block the attacker IP in AWS WAF
        if threat_data['source_ip'] and threat_data['source_ip'] != 'Unknown':
            block_ip_in_waf(threat_data['source_ip'])
        else:
            logger.warning("No valid IP address to block")
        
        # Send alert notification
        send_alert_notification(threat_data)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Threat detected and blocked',
                'ip': threat_data['source_ip'],
                'timestamp': threat_data['timestamp']
            })
        }
        
    except Exception as e:
        logger.error(f"Error processing event: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


def extract_threat_data(cloudtrail_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Extract relevant threat intelligence from CloudTrail event
    """
    try:
        source_ip = cloudtrail_event.get('sourceIPAddress', 'Unknown')
        user_agent = cloudtrail_event.get('userAgent', 'Unknown')
        event_name = cloudtrail_event.get('eventName', 'Unknown')
        event_time = cloudtrail_event.get('eventTime', datetime.utcnow().isoformat())
        aws_region = cloudtrail_event.get('awsRegion', 'Unknown')
        error_code = cloudtrail_event.get('errorCode', None)
        error_message = cloudtrail_event.get('errorMessage', None)
        
        # Extract additional user identity info
        user_identity = cloudtrail_event.get('userIdentity', {})
        principal_id = user_identity.get('principalId', 'Unknown')
        access_key_id = user_identity.get('accessKeyId', 'Unknown')
        
        # Get request parameters if available
        request_params = cloudtrail_event.get('requestParameters', {})
        
        threat_data = {
            'threat_id': f"{access_key_id}-{int(datetime.now().timestamp())}",
            'timestamp': event_time,
            'source_ip': source_ip,
            'user_agent': user_agent,
            'event_name': event_name,
            'aws_region': aws_region,
            'access_key_id': access_key_id,
            'principal_id': principal_id,
            'error_code': error_code,
            'error_message': error_message,
            'request_parameters': json.dumps(request_params),
            'detection_time': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Extracted threat data: {json.dumps(threat_data)}")
        return threat_data
        
    except Exception as e:
        logger.error(f"Error extracting threat data: {str(e)}", exc_info=True)
        return None


def log_threat(threat_data: Dict[str, Any]) -> bool:
    """
    Log threat information to DynamoDB
    """
    try:
        table = dynamodb.Table(THREAT_LOG_TABLE)
        
        response = table.put_item(Item=threat_data)
        logger.info(f"Logged threat to DynamoDB: {threat_data['threat_id']}")
        return True
        
    except Exception as e:
        logger.error(f"Error logging to DynamoDB: {str(e)}", exc_info=True)
        return False


def block_ip_in_waf(ip_address: str) -> bool:
    """
    Add attacker IP to AWS WAF IP Set for blocking
    """
    try:
        # Get current IP set
        response = wafv2.get_ip_set(
            Name=WAF_IP_SET_NAME,
            Scope=WAF_SCOPE,
            Id=WAF_IP_SET_ID
        )
        
        current_addresses = response['IPSet']['Addresses']
        lock_token = response['LockToken']
        
        # Format IP address for WAF (must include CIDR notation)
        if '/' not in ip_address:
            # Determine if IPv4 or IPv6
            if ':' in ip_address:
                ip_cidr = f"{ip_address}/128"  # IPv6
            else:
                ip_cidr = f"{ip_address}/32"  # IPv4
        else:
            ip_cidr = ip_address
        
        # Check if IP already exists
        if ip_cidr in current_addresses:
            logger.info(f"IP {ip_cidr} already in blocklist")
            return True
        
        # Add new IP to the set
        updated_addresses = current_addresses + [ip_cidr]
        
        wafv2.update_ip_set(
            Name=WAF_IP_SET_NAME,
            Scope=WAF_SCOPE,
            Id=WAF_IP_SET_ID,
            Addresses=updated_addresses,
            LockToken=lock_token
        )
        
        logger.warning(f"🔒 BLOCKED IP in WAF: {ip_cidr}")
        return True
        
    except Exception as e:
        logger.error(f"Error blocking IP in WAF: {str(e)}", exc_info=True)
        return False


def send_alert_notification(threat_data: Dict[str, Any]) -> bool:
    """
    Send SNS notification about detected threat
    """
    try:
        subject = f"🚨 HONEYTOKEN ALERT: Attacker Detected from {threat_data['source_ip']}"
        
        message = f"""
HONEYTOKEN THREAT ALERT
=======================

An attacker has been detected trying to use your canary AWS credentials!

THREAT DETAILS:
--------------
Threat ID: {threat_data['threat_id']}
Detection Time: {threat_data['detection_time']}
Event Time: {threat_data['timestamp']}

ATTACKER INFORMATION:
--------------------
Source IP: {threat_data['source_ip']}
User Agent: {threat_data['user_agent']}
AWS Region: {threat_data['aws_region']}

ACTIVITY DETAILS:
----------------
Event Name: {threat_data['event_name']}
Access Key ID: {threat_data['access_key_id']}
Principal ID: {threat_data['principal_id']}

ERROR INFORMATION:
-----------------
Error Code: {threat_data.get('error_code', 'None')}
Error Message: {threat_data.get('error_message', 'None')}

ACTIONS TAKEN:
-------------
✓ IP Address added to AWS WAF blocklist
✓ Threat logged to DynamoDB
✓ Alert notification sent

RECOMMENDED NEXT STEPS:
----------------------
1. Investigate the source IP for additional context
2. Check if this IP appears in other security logs
3. Consider reporting to abuse contacts if malicious
4. Review your honeytoken placement strategy

This is an automated alert from your Honeytoken Threat Intelligence System.
"""
        
        response = sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject,
            Message=message
        )
        
        logger.info(f"Sent alert notification. MessageId: {response['MessageId']}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending SNS notification: {str(e)}", exc_info=True)
        return False
