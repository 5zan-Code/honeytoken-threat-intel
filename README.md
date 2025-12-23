# 🍯 Serverless Honeytoken Threat Intelligence System

**Tagline:** *Trap attackers using low-cost serverless infrastructure.*

[![AWS](https://img.shields.io/badge/AWS-Lambda%20%7C%20CloudTrail%20%7C%20WAF-orange)](https://aws.amazon.com)
[![Terraform](https://img.shields.io/badge/IaC-Terraform-7B42BC)](https://www.terraform.io/)
[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

## 📋 Overview

This project implements an **active defense cybersecurity system** that deploys "honeytokens" (fake AWS credentials) to detect and automatically block attackers. When an attacker finds and attempts to use these fake credentials, the system:

1. **Detects** the unauthorized usage via CloudTrail
2. **Logs** the attacker's information to DynamoDB
3. **Blocks** their IP address using AWS WAF
4. **Alerts** you via email (SNS)

## 🏗️ Architecture

```
┌─────────────────┐
│  Honeytoken     │ (Fake AWS credentials leaked intentionally)
│  Deployment     │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────┐
│                      AWS CloudTrail                          │
│  (Logs all API calls, including canary key usage)           │
└────────┬────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────┐
│                    Amazon EventBridge                        │
│  (Filters for canary key events)                            │
└────────┬────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────┐
│                    AWS Lambda Function                       │
│  - Extracts attacker IP & metadata                          │
│  - Logs to DynamoDB                                          │
│  - Adds IP to WAF blocklist                                  │
│  - Sends SNS alert                                           │
└────┬────────────────────────────┬─────────────────┬─────────┘
     │                            │                 │
     ▼                            ▼                 ▼
┌──────────┐              ┌──────────┐      ┌─────────────┐
│ DynamoDB │              │ AWS WAF  │      │  SNS Topic  │
│ (Threat  │              │ (IP Set) │      │  (Email)    │
│  Logs)   │              └──────────┘      └─────────────┘
└──────────┘
```

## 🚀 Features

- **Zero-Permission Canary IAM User**: Automatically generated fake credentials with no actual permissions
- **Real-Time Detection**: EventBridge triggers Lambda within seconds of canary key usage
- **Automatic IP Blocking**: Detected attacker IPs are instantly added to AWS WAF blocklist
- **Threat Intelligence Logging**: All attacks logged to DynamoDB with full context
- **Email Alerts**: Immediate SNS notifications with attacker details
- **Multi-Region Support**: CloudTrail monitors across all AWS regions
- **Infrastructure as Code**: Complete Terraform deployment

## 📦 Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Compute** | AWS Lambda (Python 3.11) | Threat detection logic |
| **Logging** | AWS CloudTrail | API call monitoring |
| **Events** | Amazon EventBridge | Event-driven triggers |
| **Database** | Amazon DynamoDB | Threat log storage |
| **Security** | AWS WAF v2 | IP blocking |
| **Notifications** | Amazon SNS | Email alerts |
| **IaC** | Terraform | Infrastructure deployment |
| **Secrets** | AWS Secrets Manager | Canary credentials storage |

## 🛠️ Prerequisites

- **AWS Account** with admin access
- **Terraform** >= 1.0 ([Install](https://www.terraform.io/downloads))
- **AWS CLI** configured ([Setup Guide](https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-install.html))
- **Python 3.11+** (for local testing)
- **Email address** for receiving alerts

## 📥 Installation

### 1. Clone and Navigate

```bash
cd honeytoken-threat-intel
```

### 2. Configure Terraform Variables

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars`:

```hcl
aws_region   = "us-east-1"
environment  = "prod"
alert_email  = "security@yourcompany.com"

# Optional: Provide existing canary key or leave empty to auto-generate
canary_access_key_id = ""
```

### 3. Deploy Infrastructure

```bash
terraform init
terraform plan
terraform apply
```

**⏱️ Deployment takes ~5-7 minutes**

### 4. Confirm SNS Subscription

Check your email and **confirm the SNS subscription** to receive alerts.

### 5. Retrieve Canary Credentials

```bash
# Get the canary Access Key ID
terraform output -raw canary_access_key_id_generated

# Get the canary Secret Access Key (shown ONCE only)
terraform output -raw canary_secret_access_key

# Or retrieve from Secrets Manager
aws secretsmanager get-secret-value \
  --secret-id $(terraform output -raw canary_credentials_secret_arn) \
  --query SecretString \
  --output text | jq .
```

**⚠️ IMPORTANT**: Store these credentials securely. You'll use them as honeytokens.

## 🎯 How to Deploy Honeytokens

### Strategy 1: Fake .env File in Public GitHub Repo

Create a fake `.env` file in a public repository:

```bash
# .env
AWS_ACCESS_KEY_ID=AKIA...YOUR_CANARY_KEY...
AWS_SECRET_ACCESS_KEY=abc123...YOUR_CANARY_SECRET...
AWS_DEFAULT_REGION=us-east-1
```

**Tip**: Make the repo look like a real project with actual code to appear legitimate.

### Strategy 2: S3 Bucket with "Leaked" Credentials

Create an S3 bucket with overly permissive access and upload a file:

```bash
# config.json
{
  "aws": {
    "accessKeyId": "AKIA...YOUR_CANARY_KEY...",
    "secretAccessKey": "abc123...YOUR_CANARY_SECRET...",
    "region": "us-east-1"
  }
}
```

### Strategy 3: Comment in Public Code

```python
# main.py
# TODO: Remove these test credentials before production
# AWS_ACCESS_KEY_ID = "AKIA...YOUR_CANARY_KEY..."
# AWS_SECRET_ACCESS_KEY = "abc123...YOUR_CANARY_SECRET..."
```

### Strategy 4: Internal Documentation

Add fake credentials to internal wikis, Confluence pages, or Slack channels that might be compromised.

## 🧪 Testing the System

### Test Script

```bash
cd scripts
python3 test_honeytoken.py
```

Or manually test with AWS CLI:

```bash
export AWS_ACCESS_KEY_ID="AKIA...YOUR_CANARY_KEY..."
export AWS_SECRET_ACCESS_KEY="abc123...YOUR_CANARY_SECRET..."
aws s3 ls
```

**Expected behavior**:
1. Command fails (no permissions)
2. CloudTrail logs the API call
3. Lambda triggers within seconds
4. You receive an email alert
5. Test IP is added to WAF blocklist

## 📊 Monitoring

### View Threat Logs

```bash
# Query recent threats
aws dynamodb scan \
  --table-name $(terraform output -raw dynamodb_table_name) \
  --limit 10
```

### Check WAF Blocklist

```bash
# List blocked IPs
aws wafv2 get-ip-set \
  --scope REGIONAL \
  --id $(terraform output -raw waf_ip_set_id) \
  --name $(terraform output -raw waf_ip_set_name)
```

### Lambda Logs

```bash
# Tail Lambda logs
aws logs tail /aws/lambda/$(terraform output -raw lambda_function_name) --follow
```

### CloudWatch Dashboard

Access the AWS Console → CloudWatch → Dashboards to view:
- Threat detection rate
- Blocked IPs count
- Lambda invocations
- WAF blocked requests

## 🔐 Security Best Practices

### Canary Key Security

1. **Never use the canary key for real access** - It has zero permissions by design
2. **Store securely** - Use AWS Secrets Manager (automatically configured)
3. **Rotate periodically** - Generate new canary keys every 90 days
4. **Monitor carefully** - Any usage is malicious by definition

### IAM Key Generation Explained

The canary IAM user is created with:

```hcl
# Deny ALL actions
resource "aws_iam_user_policy" "canary_deny_all" {
  policy = jsonencode({
    Statement = [{
      Effect   = "Deny"
      Action   = "*"
      Resource = "*"
    }]
  })
}
```

**Why this works:**
- The key is **valid** and generates CloudTrail logs when used
- But it has **zero permissions**, so all API calls fail
- Failures are logged in CloudTrail, triggering our detection
- Attackers see "AccessDenied" but we see their IP and behavior

### Safe Deployment Tips

1. **Test in a separate AWS account first**
2. **Use SCPs** to prevent accidental canary key deletion
3. **Set up CloudWatch alarms** for Lambda failures
4. **Review threat logs weekly** for patterns
5. **Integrate with SIEM** (Splunk, ELK, etc.) for centralized monitoring

## 💰 Cost Estimation

| Service | Usage | Monthly Cost |
|---------|-------|--------------|
| Lambda | 100 invocations | $0.00 (Free Tier) |
| CloudTrail | 1 trail | $0.00 (First trail free) |
| DynamoDB | On-demand, 100 writes | ~$0.25 |
| SNS | 100 emails | ~$0.00 |
| WAF | 1 Web ACL + 1 IP Set | ~$5.00 |
| S3 | CloudTrail storage (1 GB) | ~$0.02 |
| **Total** | | **~$5.30/month** |

*Costs scale based on attack frequency. In typical scenarios, expect < $10/month.*

## 🔧 Advanced Configuration

### Attach WAF to Real Resources

The WAF Web ACL is created but not attached. To protect an Application Load Balancer:

```bash
aws wafv2 associate-web-acl \
  --web-acl-arn $(terraform output -raw waf_web_acl_arn) \
  --resource-arn arn:aws:elasticloadbalancing:REGION:ACCOUNT:loadbalancer/app/YOUR_ALB
```

### Add More Canary Users

```bash
cd scripts
./create_additional_canary.sh "canary-github" "For GitHub repos"
```

### Custom Alert Channels

Modify `lambda/threat_detector.py` to add:
- Slack webhooks
- PagerDuty integration
- Custom SIEM forwarding

### Threat Intelligence Enrichment

Add IP geolocation and reputation checks:

```python
# In lambda/threat_detector.py
import requests

def enrich_ip_data(ip_address):
    # Use AbuseIPDB, VirusTotal, or ipinfo.io
    response = requests.get(f"https://ipinfo.io/{ip_address}/json")
    return response.json()
```

## 📚 Project Structure

```
honeytoken-threat-intel/
├── lambda/
│   ├── threat_detector.py       # Main Lambda function
│   └── requirements.txt          # Python dependencies
├── terraform/
│   ├── main.tf                   # Provider configuration
│   ├── variables.tf              # Input variables
│   ├── outputs.tf                # Output values
│   ├── lambda.tf                 # Lambda resources
│   ├── dynamodb.tf               # DynamoDB table
│   ├── sns.tf                    # SNS topic & subscriptions
│   ├── waf.tf                    # WAF IP Set & Web ACL
│   ├── cloudtrail.tf             # CloudTrail & S3 bucket
│   ├── eventbridge.tf            # EventBridge rules
│   ├── iam_canary.tf             # Canary IAM user
│   └── terraform.tfvars.example  # Example configuration
├── scripts/
│   ├── test_honeytoken.py        # Test script
│   ├── view_threats.py           # Query threat logs
│   └── manage_waf.py             # WAF management
└── README.md                     # This file
```

## 🎓 Interview Talking Points

When discussing this project in interviews, highlight:

### Technical Depth
- **Event-driven architecture** using EventBridge and Lambda
- **Infrastructure as Code** best practices with Terraform
- **Cloud Security Posture Management (CSPM)** concepts
- **Zero Trust** principles (deny-all IAM policy)

### Security Knowledge
- Understanding of **AWS IAM** and credential lifecycle
- **CloudTrail** log analysis and threat detection
- **AWS WAF** configuration and IP blocking strategies
- **DLP (Data Loss Prevention)** via honeytoken placement

### Real-World Application
- **Incident Response** automation
- **Threat Intelligence** collection and analysis
- **Cost-effective security** using serverless
- **Scalability** - handles thousands of attacks automatically

### Business Value
- **Proactive defense** vs reactive monitoring
- **Low operational overhead** (fully automated)
- **Measurable ROI** (attacker detection rate, blocked IPs)
- **Compliance** support (audit logs, incident documentation)

## 🐛 Troubleshooting

### Lambda Not Triggering

1. Check EventBridge rule is enabled:
   ```bash
   aws events describe-rule --name <rule-name>
   ```

2. Verify CloudTrail is logging:
   ```bash
   aws cloudtrail get-trail-status --name <trail-name>
   ```

3. Check Lambda permissions:
   ```bash
   aws lambda get-policy --function-name <function-name>
   ```

### No Email Alerts

1. Confirm SNS subscription:
   ```bash
   aws sns list-subscriptions-by-topic --topic-arn <topic-arn>
   ```

2. Check spam/junk folder

3. Review Lambda logs for SNS errors

### WAF Not Blocking

1. Ensure Web ACL is associated with a resource (ALB, API Gateway, CloudFront)

2. Verify IP format in IP Set (must include `/32` for IPv4)

3. Check WAF Web ACL priority and rule configuration

## 🔄 Updates & Maintenance

### Rotate Canary Credentials

```bash
cd terraform
terraform taint aws_iam_access_key.canary_key
terraform apply
```

### Update Lambda Code

```bash
cd lambda
# Make your changes
cd ../terraform
terraform apply
```

### Clean Up Old Threat Logs

DynamoDB TTL is configured (optional). Or manually purge:

```bash
cd scripts
python3 cleanup_old_threats.py --days 90
```

## 🗑️ Cleanup

To destroy all resources:

```bash
cd terraform
terraform destroy
```

**Note**: This will:
- Delete all threat logs in DynamoDB
- Remove the WAF blocklist (attackers will no longer be blocked)
- Delete CloudTrail and S3 logs
- Remove the canary IAM user

## 📖 Additional Resources

- [AWS CloudTrail Documentation](https://docs.aws.amazon.com/cloudtrail/)
- [AWS WAF Developer Guide](https://docs.aws.amazon.com/waf/)
- [Honeytoken Strategy Guide](https://en.wikipedia.org/wiki/Honeytoken)
- [OWASP Honeypot Project](https://owasp.org/www-community/Honeypots)

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## 📜 License

MIT License - See [LICENSE](LICENSE) file for details

## ⚠️ Disclaimer

This project is for **educational and defensive security purposes only**. 

- Deploy honeytokens only in controlled environments
- Never use real credentials as honeytokens
- Ensure compliance with your organization's security policies
- Be aware of legal implications in your jurisdiction

**Use responsibly and ethically.**

## 📧 Contact

For questions or suggestions, please open an issue on GitHub.

---

**Built with ❤️ for the cybersecurity community**

*"The best defense is a good offense... and a lot of traps."* 🍯
