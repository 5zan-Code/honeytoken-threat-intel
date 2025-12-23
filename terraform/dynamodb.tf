# DynamoDB Table for Threat Logging
resource "aws_dynamodb_table" "threat_log" {
  name           = "${var.project_name}-threat-log-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"  # On-demand pricing
  hash_key       = "threat_id"
  range_key      = "timestamp"

  attribute {
    name = "threat_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "S"
  }

  attribute {
    name = "source_ip"
    type = "S"
  }

  # Global Secondary Index for querying by IP
  global_secondary_index {
    name            = "SourceIPIndex"
    hash_key        = "source_ip"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  # Enable point-in-time recovery
  point_in_time_recovery {
    enabled = true
  }

  # Enable server-side encryption
  server_side_encryption {
    enabled = true
  }

  # TTL for automatic cleanup (optional)
  ttl {
    enabled        = var.threat_log_retention_days > 0
    attribute_name = "ttl"
  }

  tags = {
    Name = "${var.project_name}-threat-log"
  }
}
