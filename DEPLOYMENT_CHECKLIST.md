# Deployment Checklist

## Pre-Deployment

- [ ] AWS Account configured with admin access
- [ ] Terraform installed (>= 1.0)
- [ ] AWS CLI configured
- [ ] Python 3.11+ installed
- [ ] Valid email address for alerts

## Deployment Steps

- [ ] Navigate to `terraform/` directory
- [ ] Copy `terraform.tfvars.example` to `terraform.tfvars`
- [ ] Edit `terraform.tfvars` with your values
- [ ] Run `terraform init`
- [ ] Run `terraform plan` to review changes
- [ ] Run `terraform apply` to deploy
- [ ] Confirm SNS subscription via email

## Post-Deployment

- [ ] Retrieve canary credentials from Terraform outputs
- [ ] Store credentials in secure password manager
- [ ] Test system with `scripts/test_honeytoken.py`
- [ ] Verify email alert received
- [ ] Check DynamoDB table for threat log
- [ ] Verify WAF IP Set has your test IP
- [ ] Deploy honeytokens in chosen locations

## Monitoring Setup

- [ ] Set up CloudWatch dashboard
- [ ] Configure additional SNS subscribers if needed
- [ ] Set up CloudWatch alarms for Lambda errors
- [ ] Integrate with SIEM (optional)
- [ ] Schedule weekly threat log reviews

## Optional Enhancements

- [ ] Attach WAF Web ACL to ALB/API Gateway/CloudFront
- [ ] Add Slack webhook integration
- [ ] Configure IP geolocation enrichment
- [ ] Set up automated threat reports
- [ ] Create additional canary users for different scenarios

## Security Hardening

- [ ] Review IAM policies for least privilege
- [ ] Enable MFA on AWS account
- [ ] Set up AWS Config rules
- [ ] Configure AWS GuardDuty
- [ ] Enable AWS Security Hub

## Documentation

- [ ] Document honeytoken deployment locations
- [ ] Create runbook for incident response
- [ ] Train team on system operation
- [ ] Set up rotation schedule for canary keys
