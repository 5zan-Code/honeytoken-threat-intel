output "lambda_function_name" {
  description = "Name of the threat detector Lambda function"
  value       = aws_lambda_function.threat_detector.function_name
}

output "lambda_function_arn" {
  description = "ARN of the threat detector Lambda function"
  value       = aws_lambda_function.threat_detector.arn
}

output "dynamodb_table_name" {
  description = "Name of the threat log DynamoDB table"
  value       = aws_dynamodb_table.threat_log.name
}

output "sns_topic_arn" {
  description = "ARN of the SNS topic for alerts"
  value       = aws_sns_topic.threat_alerts.arn
}

output "waf_ip_set_id" {
  description = "ID of the WAF IP Set for blocking attackers"
  value       = aws_wafv2_ip_set.attacker_blocklist.id
}

output "waf_ip_set_arn" {
  description = "ARN of the WAF IP Set"
  value       = aws_wafv2_ip_set.attacker_blocklist.arn
}

output "cloudtrail_name" {
  description = "Name of the CloudTrail (if created)"
  value       = var.enable_cloudtrail ? aws_cloudtrail.honeytoken_trail[0].name : "N/A"
}

output "cloudtrail_s3_bucket" {
  description = "S3 bucket for CloudTrail logs"
  value       = var.enable_cloudtrail ? aws_s3_bucket.cloudtrail_bucket[0].id : var.cloudtrail_bucket_name
}

output "eventbridge_rule_name" {
  description = "Name of the EventBridge rule"
  value       = aws_cloudwatch_event_rule.canary_key_usage.name
}

output "canary_user_name" {
  description = "Name of the canary IAM user"
  value       = aws_iam_user.canary_user.name
}

output "canary_user_arn" {
  description = "ARN of the canary IAM user"
  value       = aws_iam_user.canary_user.arn
}

output "setup_complete_message" {
  description = "Setup completion message with next steps"
  value = <<-EOT
    
    ✅ Honeytoken Threat Intelligence System Deployed Successfully!
    
    📋 NEXT STEPS:
    1. Confirm SNS subscription: Check ${var.alert_email} for confirmation email
    2. Note your canary Access Key ID: ${var.canary_access_key_id}
    3. Deploy this key as a honeytoken (see README.md for strategies)
    4. Monitor the system via CloudWatch Logs: /aws/lambda/${aws_lambda_function.threat_detector.function_name}
    
    🔍 MONITORING:
    - Threat Logs: DynamoDB table '${aws_dynamodb_table.threat_log.name}'
    - WAF Blocklist: IP Set '${aws_wafv2_ip_set.attacker_blocklist.name}'
    - Alerts: SNS topic '${aws_sns_topic.threat_alerts.name}'
    
    ⚠️  IMPORTANT: Keep your canary Access Key ID secret and only deploy it in honeytokens!
  EOT
}
