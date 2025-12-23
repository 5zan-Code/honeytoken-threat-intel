# EventBridge Rule to trigger Lambda on CloudTrail events
resource "aws_cloudwatch_event_rule" "canary_key_usage" {
  name        = "${var.project_name}-canary-detection-${var.environment}"
  description = "Detect usage of canary IAM access key"

  event_pattern = jsonencode({
    source      = ["aws.iam", "aws.sts", "aws.s3", "aws.ec2", "aws.lambda"]
    detail-type = ["AWS API Call via CloudTrail"]
    detail = {
      userIdentity = {
        type = ["IAMUser"]
        accessKeyId = [
          var.canary_access_key_id != "" ? var.canary_access_key_id : aws_iam_access_key.canary_key.id
        ]
      }
    }
  })

  tags = {
    Name = "${var.project_name}-canary-detection"
  }
}

# EventBridge Target - Lambda Function
resource "aws_cloudwatch_event_target" "lambda_target" {
  rule      = aws_cloudwatch_event_rule.canary_key_usage.name
  target_id = "ThreatDetectorLambda"
  arn       = aws_lambda_function.threat_detector.arn
}

# Additional EventBridge Rule for generic IAM events (broader detection)
resource "aws_cloudwatch_event_rule" "iam_activity" {
  name        = "${var.project_name}-iam-activity-${var.environment}"
  description = "Monitor all IAM-related API calls for canary user"

  event_pattern = jsonencode({
    source      = ["aws.iam"]
    detail-type = ["AWS API Call via CloudTrail"]
    detail = {
      userIdentity = {
        userName = [aws_iam_user.canary_user.name]
      }
    }
  })

  tags = {
    Name = "${var.project_name}-iam-activity"
  }
}

# Target for IAM activity rule
resource "aws_cloudwatch_event_target" "iam_activity_target" {
  rule      = aws_cloudwatch_event_rule.iam_activity.name
  target_id = "IAMActivityLambda"
  arn       = aws_lambda_function.threat_detector.arn
}

# Lambda permission for IAM activity rule
resource "aws_lambda_permission" "allow_iam_activity" {
  statement_id  = "AllowIAMActivityEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.threat_detector.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.iam_activity.arn
}
