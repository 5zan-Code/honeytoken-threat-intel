variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "honeytoken-threat-intel"
}

variable "canary_access_key_id" {
  description = "The fake/canary IAM Access Key ID to monitor"
  type        = string
  sensitive   = true
}

variable "alert_email" {
  description = "Email address to receive threat alerts"
  type        = string
}

variable "waf_scope" {
  description = "WAF scope - REGIONAL for ALB/API Gateway, CLOUDFRONT for CloudFront"
  type        = string
  default     = "REGIONAL"
  
  validation {
    condition     = contains(["REGIONAL", "CLOUDFRONT"], var.waf_scope)
    error_message = "WAF scope must be either REGIONAL or CLOUDFRONT"
  }
}

variable "enable_cloudtrail" {
  description = "Whether to create a new CloudTrail (set to false if you already have one)"
  type        = bool
  default     = true
}

variable "cloudtrail_bucket_name" {
  description = "S3 bucket name for CloudTrail logs (leave empty to create new)"
  type        = string
  default     = ""
}

variable "lambda_memory_size" {
  description = "Memory size for Lambda function in MB"
  type        = number
  default     = 256
}

variable "lambda_timeout" {
  description = "Timeout for Lambda function in seconds"
  type        = number
  default     = 60
}

variable "threat_log_retention_days" {
  description = "Number of days to retain threat logs in DynamoDB (0 = never expire)"
  type        = number
  default     = 90
}
