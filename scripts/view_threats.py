#!/usr/bin/env python3
"""
View and analyze threat logs from DynamoDB
"""

import boto3
import json
import sys
from datetime import datetime, timedelta
from typing import List, Dict
import argparse


def get_recent_threats(table_name: str, hours: int = 24) -> List[Dict]:
    """
    Retrieve recent threats from DynamoDB
    """
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(table_name)
    
    try:
        response = table.scan()
        items = response.get('Items', [])
        
        # Continue scanning if there are more items
        while 'LastEvaluatedKey' in response:
            response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
            items.extend(response.get('Items', []))
        
        # Filter by time if needed
        if hours > 0:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            items = [
                item for item in items
                if datetime.fromisoformat(item.get('detection_time', '').replace('Z', '+00:00'))
                > cutoff_time
            ]
        
        # Sort by detection time
        items.sort(key=lambda x: x.get('detection_time', ''), reverse=True)
        
        return items
    
    except Exception as e:
        print(f"Error retrieving threats: {e}")
        return []


def display_threats(threats: List[Dict]):
    """
    Display threats in a readable format
    """
    if not threats:
        print("\n✅ No threats detected in the specified time period")
        return
    
    print(f"\n🚨 Found {len(threats)} threat(s):\n")
    print("=" * 100)
    
    for i, threat in enumerate(threats, 1):
        print(f"\nThreat #{i}")
        print("-" * 100)
        print(f"  Threat ID:       {threat.get('threat_id', 'N/A')}")
        print(f"  Detection Time:  {threat.get('detection_time', 'N/A')}")
        print(f"  Event Time:      {threat.get('timestamp', 'N/A')}")
        print(f"  Source IP:       {threat.get('source_ip', 'N/A')}")
        print(f"  AWS Region:      {threat.get('aws_region', 'N/A')}")
        print(f"  Event Name:      {threat.get('event_name', 'N/A')}")
        print(f"  User Agent:      {threat.get('user_agent', 'N/A')}")
        print(f"  Access Key ID:   {threat.get('access_key_id', 'N/A')}")
        
        if threat.get('error_code'):
            print(f"  Error Code:      {threat.get('error_code', 'N/A')}")
        if threat.get('error_message'):
            print(f"  Error Message:   {threat.get('error_message', 'N/A')}")


def get_threat_statistics(threats: List[Dict]) -> Dict:
    """
    Calculate statistics from threat data
    """
    if not threats:
        return {}
    
    unique_ips = set(threat.get('source_ip') for threat in threats)
    unique_regions = set(threat.get('aws_region') for threat in threats)
    event_types = {}
    
    for threat in threats:
        event_name = threat.get('event_name', 'Unknown')
        event_types[event_name] = event_types.get(event_name, 0) + 1
    
    return {
        'total_threats': len(threats),
        'unique_ips': len(unique_ips),
        'unique_regions': len(unique_regions),
        'ips': unique_ips,
        'regions': unique_regions,
        'event_types': event_types
    }


def display_statistics(stats: Dict):
    """
    Display threat statistics
    """
    if not stats:
        return
    
    print("\n" + "=" * 100)
    print("📊 THREAT STATISTICS")
    print("=" * 100)
    print(f"\nTotal Threats Detected:  {stats['total_threats']}")
    print(f"Unique IP Addresses:     {stats['unique_ips']}")
    print(f"Unique AWS Regions:      {stats['unique_regions']}")
    
    print("\n🌍 Attacker IPs:")
    for ip in sorted(stats['ips']):
        print(f"   • {ip}")
    
    print("\n🗺️  AWS Regions Targeted:")
    for region in sorted(stats['regions']):
        print(f"   • {region}")
    
    print("\n📋 Event Types:")
    for event, count in sorted(stats['event_types'].items(), key=lambda x: x[1], reverse=True):
        print(f"   • {event}: {count}")
    
    print()


def export_to_json(threats: List[Dict], filename: str):
    """
    Export threats to JSON file
    """
    try:
        with open(filename, 'w') as f:
            json.dump(threats, f, indent=2, default=str)
        print(f"\n✅ Threats exported to {filename}")
    except Exception as e:
        print(f"\n❌ Error exporting threats: {e}")


def main():
    parser = argparse.ArgumentParser(
        description='View and analyze honeytoken threat logs'
    )
    parser.add_argument(
        '--table',
        help='DynamoDB table name',
        required=True
    )
    parser.add_argument(
        '--hours',
        type=int,
        default=24,
        help='Show threats from last N hours (default: 24, 0 = all)'
    )
    parser.add_argument(
        '--export',
        help='Export threats to JSON file'
    )
    parser.add_argument(
        '--stats-only',
        action='store_true',
        help='Show only statistics, not individual threats'
    )
    
    args = parser.parse_args()
    
    print(f"\n🔍 Querying threat logs from table: {args.table}")
    
    if args.hours > 0:
        print(f"   Timeframe: Last {args.hours} hour(s)")
    else:
        print("   Timeframe: All time")
    
    # Retrieve threats
    threats = get_recent_threats(args.table, args.hours)
    
    # Display threats
    if not args.stats_only:
        display_threats(threats)
    
    # Display statistics
    stats = get_threat_statistics(threats)
    display_statistics(stats)
    
    # Export if requested
    if args.export:
        export_to_json(threats, args.export)


if __name__ == "__main__":
    main()
