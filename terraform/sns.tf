# SNS Topic for Threat Alerts
resource "aws_sns_topic" "threat_alerts" {
  name              = "${var.project_name}-alerts-${var.environment}"
  display_name      = "Honeytoken Threat Alerts"
  kms_master_key_id = "alias/aws/sns"  # Encrypt messages

  tags = {
    Name = "${var.project_name}-alerts"
  }
}

# SNS Topic Subscription (Email)
resource "aws_sns_topic_subscription" "email_alert" {
  topic_arn = aws_sns_topic.threat_alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# SNS Topic Policy (allow Lambda to publish)
resource "aws_sns_topic_policy" "threat_alerts_policy" {
  arn = aws_sns_topic.threat_alerts.arn

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowLambdaPublish"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
        Action   = "SNS:Publish"
        Resource = aws_sns_topic.threat_alerts.arn
        Condition = {
          ArnEquals = {
            "aws:SourceArn" = aws_lambda_function.threat_detector.arn
          }
        }
      }
    ]
  })
}
