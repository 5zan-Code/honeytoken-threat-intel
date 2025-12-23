# Create a "Canary" IAM User with zero permissions
resource "aws_iam_user" "canary_user" {
  name = "${var.project_name}-canary-user-${var.environment}"
  path = "/honeytokens/"

  tags = {
    Name        = "${var.project_name}-canary"
    Description = "Honeytoken user - DO NOT USE FOR REAL ACCESS"
    Type        = "Honeytoken"
  }
}

# Create Access Key for the Canary User
resource "aws_iam_access_key" "canary_key" {
  user = aws_iam_user.canary_user.name
}

# Attach a deny-all policy to ensure the key has NO permissions
resource "aws_iam_user_policy" "canary_deny_all" {
  name = "DenyAllActions"
  user = aws_iam_user.canary_user.name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "DenyEverything"
        Effect   = "Deny"
        Action   = "*"
        Resource = "*"
      }
    ]
  })
}

# Store the secret key in AWS Secrets Manager for safe keeping
resource "aws_secretsmanager_secret" "canary_credentials" {
  name                    = "${var.project_name}-canary-credentials-${var.environment}"
  description             = "Canary IAM credentials for honeytoken system"
  recovery_window_in_days = 7

  tags = {
    Name = "${var.project_name}-canary-credentials"
  }
}

resource "aws_secretsmanager_secret_version" "canary_credentials" {
  secret_id = aws_secretsmanager_secret.canary_credentials.id
  secret_string = jsonencode({
    access_key_id     = aws_iam_access_key.canary_key.id
    secret_access_key = aws_iam_access_key.canary_key.secret
    user_name         = aws_iam_user.canary_user.name
    created_at        = timestamp()
    warning           = "HONEYTOKEN - DO NOT USE FOR REAL ACCESS"
  })
}

# Output for the canary key (marked sensitive)
output "canary_access_key_id_generated" {
  description = "The generated canary Access Key ID (only shown if not provided via variable)"
  value       = aws_iam_access_key.canary_key.id
  sensitive   = true
}

output "canary_secret_access_key" {
  description = "The canary Secret Access Key (STORE SECURELY - shown once only)"
  value       = aws_iam_access_key.canary_key.secret
  sensitive   = true
}

output "canary_credentials_secret_arn" {
  description = "ARN of the Secrets Manager secret containing canary credentials"
  value       = aws_secretsmanager_secret.canary_credentials.arn
}
