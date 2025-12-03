#!/usr/bin/env python3
"""
Log Viewer & Analyzer - Doubly AI Chatbot
Simple script to view and analyze chatbot logs
"""

import os
import re
from datetime import datetime, date
from collections import Counter
import argparse


def get_log_file(date_str=None):
    """Get log file path for a specific date or today."""
    if date_str:
        log_date = date_str
    else:
        log_date = date.today().strftime("%Y%m%d")
    
    log_file = f"logs/chatbot_{log_date}.log"
    
    if not os.path.exists(log_file):
        print(f"❌ Log file not found: {log_file}")
        print(f"📁 Available logs:")
        list_all_logs()
        return None
    
    return log_file


def list_all_logs():
    """List all available log files."""
    if not os.path.exists("logs"):
        print("❌ Logs directory not found")
        return
    
    log_files = sorted([f for f in os.listdir("logs") if f.endswith('.log')])
    
    if not log_files:
        print("📭 No log files found")
        return
    
    print(f"{'Date':<15} {'File':<30} {'Size':<10}")
    print("-" * 55)
    
    for log_file in log_files:
        file_path = os.path.join("logs", log_file)
        size = os.path.getsize(file_path)
        size_str = f"{size / 1024:.1f} KB" if size > 1024 else f"{size} bytes"
        
        # Extract date from filename
        date_match = re.search(r'(\d{8})', log_file)
        if date_match:
            date_str = date_match.group(1)
            formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
        else:
            formatted_date = "unknown"
        
        print(f"{formatted_date:<15} {log_file:<30} {size_str:<10}")


def analyze_log(log_file):
    """Analyze a log file and print statistics."""
    
    print(f"\n{'='*70}")
    print(f"📊 Log Analysis - {log_file}")
    print(f"{'='*70}\n")
    
    with open(log_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Count different events
    chat_requests = len(re.findall(r'📨 Chat request', content))
    leads_captured = len(re.findall(r'🎯 Lead captured', content))
    errors = len(re.findall(r'ERROR', content))
    warnings = len(re.findall(r'WARNING', content))
    
    # Extract token usage
    token_pattern = r'Tokens used: (\d+)'
    tokens = [int(m) for m in re.findall(token_pattern, content)]
    total_tokens = sum(tokens)
    avg_tokens = total_tokens / len(tokens) if tokens else 0
    
    # Extract IP addresses
    ip_pattern = r'Chat request from ([\d\.]+)'
    ips = re.findall(ip_pattern, content)
    unique_ips = len(set(ips))
    
    # Print statistics
    print("📈 GENERAL STATISTICS")
    print(f"   💬 Total Chat Requests: {chat_requests}")
    print(f"   👥 Unique Users (IPs): {unique_ips}")
    print(f"   🎯 Leads Captured: {leads_captured}")
    print(f"   ⚠️  Warnings: {warnings}")
    print(f"   ❌ Errors: {errors}")
    
    print(f"\n🔢 TOKEN USAGE")
    print(f"   📊 Total Tokens: {total_tokens:,}")
    print(f"   📈 Average Tokens/Request: {avg_tokens:.1f}")
    print(f"   💰 Estimated Cost: ${(total_tokens / 1_000_000) * 0.15:.4f}")  # gpt-4o-mini pricing
    
    # Calculate conversion rate
    if chat_requests > 0:
        conversion_rate = (leads_captured / chat_requests) * 100
        print(f"\n💼 CONVERSION METRICS")
        print(f"   📊 Lead Conversion Rate: {conversion_rate:.1f}%")
        
        if conversion_rate < 10:
            print(f"   💡 Tip: Conversion rate is low. Review chatbot responses.")
        elif conversion_rate > 30:
            print(f"   ✨ Excellent conversion rate!")
    
    # Top IPs
    if ips:
        ip_counts = Counter(ips)
        print(f"\n👥 TOP 5 USERS (by chat count)")
        for ip, count in ip_counts.most_common(5):
            print(f"   {ip:<15} - {count} chats")
    
    print(f"\n{'='*70}\n")


def view_errors(log_file):
    """Display all errors from log file."""
    
    print(f"\n{'='*70}")
    print(f"❌ Errors in {log_file}")
    print(f"{'='*70}\n")
    
    with open(log_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    error_count = 0
    for i, line in enumerate(lines):
        if 'ERROR' in line:
            error_count += 1
            print(f"Error #{error_count}:")
            print(f"  {line.strip()}")
            # Print next 2 lines for context
            if i + 1 < len(lines):
                print(f"  {lines[i + 1].strip()}")
            if i + 2 < len(lines):
                print(f"  {lines[i + 2].strip()}")
            print()
    
    if error_count == 0:
        print("✅ No errors found!")
    else:
        print(f"Total errors found: {error_count}")
    
    print(f"{'='*70}\n")


def view_leads(log_file):
    """Display all captured leads from log file."""
    
    print(f"\n{'='*70}")
    print(f"🎯 Leads Captured in {log_file}")
    print(f"{'='*70}\n")
    
    with open(log_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract lead captures
    lead_pattern = r'🎯 Lead captured: ([^-]+) - (.+)'
    leads = re.findall(lead_pattern, content)
    
    if not leads:
        print("📭 No leads captured yet")
    else:
        print(f"{'Name':<30} {'Contact':<40}")
        print("-" * 70)
        for name, contact in leads:
            print(f"{name.strip():<30} {contact.strip():<40}")
        
        print(f"\nTotal leads: {len(leads)}")
    
    print(f"{'='*70}\n")


def view_recent(log_file, lines=20):
    """Display recent log entries."""
    
    print(f"\n{'='*70}")
    print(f"📜 Last {lines} lines from {log_file}")
    print(f"{'='*70}\n")
    
    with open(log_file, 'r', encoding='utf-8') as f:
        all_lines = f.readlines()
    
    recent_lines = all_lines[-lines:]
    
    for line in recent_lines:
        # Color code by log level
        if 'ERROR' in line:
            print(f"❌ {line.strip()}")
        elif 'WARNING' in line:
            print(f"⚠️  {line.strip()}")
        elif '🎯 Lead captured' in line:
            print(f"🎯 {line.strip()}")
        elif '📨 Chat request' in line:
            print(f"💬 {line.strip()}")
        else:
            print(f"   {line.strip()}")
    
    print(f"\n{'='*70}\n")


def search_logs(log_file, keyword):
    """Search for keyword in log file."""
    
    print(f"\n{'='*70}")
    print(f"🔍 Searching for '{keyword}' in {log_file}")
    print(f"{'='*70}\n")
    
    with open(log_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    results = []
    for i, line in enumerate(lines):
        if keyword.lower() in line.lower():
            results.append((i + 1, line.strip()))
    
    if not results:
        print(f"❌ No results found for '{keyword}'")
    else:
        for line_num, line in results:
            print(f"Line {line_num}: {line}")
        print(f"\nTotal matches: {len(results)}")
    
    print(f"{'='*70}\n")


def main():
    parser = argparse.ArgumentParser(
        description="View and analyze Doubly AI Chatbot logs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python view_logs.py                    # Analyze today's log
  python view_logs.py --list             # List all logs
  python view_logs.py --date 20241203    # Analyze specific date
  python view_logs.py --errors           # Show errors only
  python view_logs.py --leads            # Show captured leads
  python view_logs.py --recent 50        # Show last 50 lines
  python view_logs.py --search "error"   # Search for keyword
        """
    )
    
    parser.add_argument('--list', action='store_true', 
                        help='List all available log files')
    parser.add_argument('--date', type=str, 
                        help='Date in YYYYMMDD format (default: today)')
    parser.add_argument('--errors', action='store_true', 
                        help='Show only errors')
    parser.add_argument('--leads', action='store_true', 
                        help='Show captured leads')
    parser.add_argument('--recent', type=int, metavar='N', 
                        help='Show last N lines')
    parser.add_argument('--search', type=str, 
                        help='Search for keyword')
    parser.add_argument('--analyze', action='store_true', 
                        help='Show detailed analysis (default)')
    
    args = parser.parse_args()
    
    # Print header
    print("\n" + "="*70)
    print("🤖 Doubly AI Chatbot - Log Viewer")
    print("="*70)
    
    # List logs
    if args.list:
        list_all_logs()
        return
    
    # Get log file
    log_file = get_log_file(args.date)
    if not log_file:
        return
    
    # Execute command
    if args.errors:
        view_errors(log_file)
    elif args.leads:
        view_leads(log_file)
    elif args.recent:
        view_recent(log_file, args.recent)
    elif args.search:
        search_logs(log_file, args.search)
    else:
        # Default: analyze
        analyze_log(log_file)


if __name__ == "__main__":
    main()
