# AWS WAF v2 IP Set for Blocking Attacker IPs
resource "aws_wafv2_ip_set" "attacker_blocklist" {
  name               = "${var.project_name}-blocklist-${var.environment}"
  description        = "IP addresses of detected honeytoken attackers"
  scope              = var.waf_scope
  ip_address_version = "IPV4"

  # Start with empty addresses list
  addresses = []

  tags = {
    Name = "${var.project_name}-attacker-blocklist"
  }
}

# WAF Web ACL with IP Set Rule
resource "aws_wafv2_web_acl" "honeytoken_waf" {
  name        = "${var.project_name}-waf-${var.environment}"
  description = "WAF to block honeytoken attackers"
  scope       = var.waf_scope

  default_action {
    allow {}
  }

  # Rule to block IPs in our IP Set
  rule {
    name     = "BlockHoneytokenAttackers"
    priority = 1

    action {
      block {}
    }

    statement {
      ip_set_reference_statement {
        arn = aws_wafv2_ip_set.attacker_blocklist.arn
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "BlockHoneytokenAttackers"
      sampled_requests_enabled   = true
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "${var.project_name}-waf"
    sampled_requests_enabled   = true
  }

  tags = {
    Name = "${var.project_name}-waf"
  }
}

# CloudWatch Log Group for WAF Logs
resource "aws_cloudwatch_log_group" "waf_logs" {
  name              = "/aws/wafv2/${var.project_name}-${var.environment}"
  retention_in_days = 30

  tags = {
    Name = "${var.project_name}-waf-logs"
  }
}

# WAF Logging Configuration
resource "aws_wafv2_web_acl_logging_configuration" "waf_logging" {
  resource_arn            = aws_wafv2_web_acl.honeytoken_waf.arn
  log_destination_configs = [aws_cloudwatch_log_group.waf_logs.arn]

  redacted_fields {
    single_header {
      name = "authorization"
    }
  }
}
