#!/usr/bin/env python3
"""
Simple JSON Results Viewer
Usage: python view_results.py results.json
"""

import json
import sys
from pathlib import Path


def print_section(title, content=""):
    """Print a formatted section."""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)
    if content:
        print(f"\n{content}\n")


def view_json_results(json_file):
    """Display JSON results in a readable format."""

    # Load JSON file
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: File '{json_file}' not found!")
        return
    except json.JSONDecodeError:
        print(f"❌ Error: Invalid JSON in '{json_file}'!")
        return

    # Extract main sections
    query = data.get('query', 'Unknown')
    final_analysis = data.get('final_analysis', {})
    metadata = data.get('metadata', {})
    specialist_reports = data.get('specialist_reports', {})

    # Display results
    print("\n" + "="*80)
    print("  📊 SUPPLY CHAIN RISK ANALYSIS - DETAILED VIEW")
    print("="*80)

    print(f"\n🔍 QUERY: {query}")
    print(f"📅 DATE: {metadata.get('start_time', 'Unknown')}")

    # Risk Level
    risk_level = final_analysis.get('overall_risk_level', 'unknown').upper()
    indicators = {'HIGH': '[!!!]', 'MEDIUM': '[!!]', 'LOW': '[!]', 'UNKNOWN': '[?]'}
    indicator = indicators.get(risk_level, '[?]')

    print(f"\n{indicator} OVERALL RISK LEVEL: {risk_level}")
    print("-" * 80)

    # Executive Summary
    summary = final_analysis.get('executive_summary', 'No summary available')
    print(f"\n💡 WHAT THIS MEANS:")
    print(f"   {summary}\n")

    # Critical Findings
    findings = final_analysis.get('critical_findings', [])
    if findings:
        print(f"\n⚠️  KEY RISKS IDENTIFIED:")
        for i, finding in enumerate(findings, 1):
            print(f"   {i}. {finding}\n")

    # Recommendations
    recommendations = final_analysis.get('prioritized_recommendations', [])
    if recommendations:
        print(f"\n✅ RECOMMENDED ACTIONS:")
        for i, rec in enumerate(recommendations, 1):
            if isinstance(rec, dict):
                priority = rec.get('priority', 'N/A').upper()
                action = rec.get('action', 'No action')
                timeline = rec.get('timeline', 'N/A')
                owner = rec.get('owner', 'N/A')

                print(f"   {i}. Priority: {priority} | When: {timeline}")
                print(f"      Action: {action}")
                if owner != 'N/A':
                    print(f"      Who: {owner}")
                print()

    # Analysis Details
    print("\n" + "-" * 80)
    print("📈 ANALYSIS DETAILS:")
    print(f"   News Articles Analyzed: {metadata.get('articles_count', 0)}")

    if specialist_reports:
        specialists = ', '.join(specialist_reports.keys())
        print(f"   Expert Specialists: {specialists}")

    # Advanced patterns used
    if data.get('reflection_critique'):
        print(f"   🔄 Reflection: Used (self-critique applied)")

    if data.get('cot_reasoning', {}).get('steps'):
        steps = len(data['cot_reasoning']['steps'])
        print(f"   🧠 Chain-of-Thought: Used ({steps} reasoning steps)")

    # Confidence
    confidence = final_analysis.get('confidence_assessment', {})
    if confidence:
        conf_score = confidence.get('overall_confidence', 0)
        print(f"   📊 Analysis Confidence: {conf_score:.0%}")

    # Errors
    errors = data.get('errors', [])
    if errors:
        print(f"\n⚠️  WARNINGS ({len(errors)}):")
        for error in errors[:5]:
            print(f"   - {error}")

    print("\n" + "="*80)

    # Show detailed specialist reports if requested
    if len(sys.argv) > 2 and sys.argv[2] == '--detailed':
        print("\n📋 DETAILED SPECIALIST REPORTS:\n")
        for specialist, report in specialist_reports.items():
            print(f"\n{specialist.upper()} SPECIALIST:")
            print(f"   Risk Level: {report.get('risk_level', 'N/A').upper()}")
            print(f"   Confidence: {report.get('confidence_score', 0):.0%}")

            findings = report.get('findings', [])
            if findings:
                print(f"\n   Findings:")
                for i, finding in enumerate(findings, 1):
                    print(f"      {i}. {finding}")

            recommendations = report.get('recommendations', [])
            if recommendations:
                print(f"\n   Recommendations:")
                for i, rec in enumerate(recommendations, 1):
                    print(f"      {i}. {rec}")
            print()


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("""
╔══════════════════════════════════════════════════════════════╗
║          JSON Results Viewer - Simple & Easy                 ║
╚══════════════════════════════════════════════════════════════╝

Usage:
  python view_results.py <json_file>

Examples:
  python view_results.py results.json
  python view_results.py complete_test.json
  python view_results.py results.json --detailed

Options:
  --detailed    Show full specialist reports

Tip: Drag and drop the JSON file onto this script!
""")
        sys.exit(1)

    json_file = sys.argv[1]
    view_json_results(json_file)


if __name__ == "__main__":
    main()
