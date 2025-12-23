# Package Lambda function
data "archive_file" "lambda_package" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda"
  output_path = "${path.module}/lambda_function.zip"
}

# CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.project_name}-threat-detector-${var.environment}"
  retention_in_days = 30

  tags = {
    Name = "${var.project_name}-lambda-logs"
  }
}

# IAM Role for Lambda
resource "aws_iam_role" "lambda_role" {
  name = "${var.project_name}-lambda-role-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-lambda-role"
  }
}

# IAM Policy for Lambda
resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.project_name}-lambda-policy"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "CloudWatchLogs"
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "${aws_cloudwatch_log_group.lambda_logs.arn}:*"
      },
      {
        Sid    = "DynamoDBAccess"
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:GetItem",
          "dynamodb:Query",
          "dynamodb:Scan"
        ]
        Resource = [
          aws_dynamodb_table.threat_log.arn,
          "${aws_dynamodb_table.threat_log.arn}/index/*"
        ]
      },
      {
        Sid    = "SNSPublish"
        Effect = "Allow"
        Action = [
          "sns:Publish"
        ]
        Resource = aws_sns_topic.threat_alerts.arn
      },
      {
        Sid    = "WAFManagement"
        Effect = "Allow"
        Action = [
          "wafv2:GetIPSet",
          "wafv2:UpdateIPSet"
        ]
        Resource = aws_wafv2_ip_set.attacker_blocklist.arn
      }
    ]
  })
}

# Lambda Function
resource "aws_lambda_function" "threat_detector" {
  filename         = data.archive_file.lambda_package.output_path
  function_name    = "${var.project_name}-threat-detector-${var.environment}"
  role             = aws_iam_role.lambda_role.arn
  handler          = "threat_detector.lambda_handler"
  source_code_hash = data.archive_file.lambda_package.output_base64sha256
  runtime          = "python3.11"
  timeout          = var.lambda_timeout
  memory_size      = var.lambda_memory_size

  environment {
    variables = {
      CANARY_ACCESS_KEY_ID = var.canary_access_key_id != "" ? var.canary_access_key_id : aws_iam_access_key.canary_key.id
      THREAT_LOG_TABLE     = aws_dynamodb_table.threat_log.name
      SNS_TOPIC_ARN        = aws_sns_topic.threat_alerts.arn
      WAF_IP_SET_NAME      = aws_wafv2_ip_set.attacker_blocklist.name
      WAF_IP_SET_ID        = aws_wafv2_ip_set.attacker_blocklist.id
      WAF_SCOPE            = var.waf_scope
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.lambda_logs,
    aws_iam_role_policy.lambda_policy
  ]

  tags = {
    Name = "${var.project_name}-threat-detector"
  }
}

# Lambda Permission for EventBridge
resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.threat_detector.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.canary_key_usage.arn
}
