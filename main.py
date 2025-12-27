"""
Main CLI interface for Supply Chain Risk Assessment system.
"""

import argparse
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.graph.workflow import run_workflow
from src.memory.memory_system import MemorySystem
from src.metrics.tracker import MetricsTracker
from src.utils.logging_config import setup_logging, get_logger


def print_banner():
    """Print application banner."""
    banner = """
================================================================
     Supply Chain Risk Assessment - Multi-Agent System
              Powered by LangGraph & Groq LLMs
================================================================
"""
    print(banner)


def print_analysis_summary(result: dict):
    """
    Print a formatted summary of the analysis.

    Args:
        result: Analysis result dictionary
    """
    print("\n" + "="*80)
    print("  SUPPLY CHAIN RISK ANALYSIS - RESULTS")
    print("="*80)

    final_analysis = result.get('final_analysis', {})
    metadata = result.get('metadata', {})

    # Risk Level with visual indicator
    risk_level = final_analysis.get('overall_risk_level', 'unknown').upper()
    risk_indicator = {
        'HIGH': '[!!!]',
        'MEDIUM': '[!!]',
        'LOW': '[!]',
        'UNKNOWN': '[?]'
    }.get(risk_level, '[?]')

    print(f"\n{risk_indicator} OVERALL RISK LEVEL: {risk_level}")
    print("-" * 80)

    # Executive Summary
    print(f"\nWHAT THIS MEANS:")
    summary = final_analysis.get('executive_summary', 'No summary available')
    # Wrap text at 75 characters for readability
    import textwrap
    wrapped_summary = textwrap.fill(summary, width=75, initial_indent='  ', subsequent_indent='  ')
    print(wrapped_summary)

    # Critical Findings
    critical_findings = final_analysis.get('critical_findings', [])
    if critical_findings:
        print(f"\nKEY RISKS IDENTIFIED:")
        print("  (These are the main problems found)")
        for i, finding in enumerate(critical_findings[:5], 1):
            wrapped = textwrap.fill(finding, width=72, initial_indent=f'  {i}. ', subsequent_indent='     ')
            print(wrapped)

    # Recommendations
    recommendations = final_analysis.get('prioritized_recommendations', [])
    if recommendations:
        print(f"\nRECOMMENDED ACTIONS:")
        print("  (What you should do to reduce risk)")
        for i, rec in enumerate(recommendations[:5], 1):
            if isinstance(rec, dict):
                priority = rec.get('priority', 'N/A').upper()
                action = rec.get('action', 'No action specified')
                timeline = rec.get('timeline', 'N/A')
                owner = rec.get('owner', 'N/A')

                print(f"  {i}. Priority: {priority} | When: {timeline}")
                wrapped_action = textwrap.fill(action, width=70, initial_indent='     Action: ', subsequent_indent='             ')
                print(wrapped_action)
                if owner != 'N/A':
                    print(f"     Who: {owner}")
            else:
                wrapped = textwrap.fill(str(rec), width=72, initial_indent=f'  {i}. ', subsequent_indent='     ')
                print(wrapped)

    # System Information
    print(f"\n" + "-" * 80)
    print(f"ANALYSIS DETAILS:")
    print(f"  News Articles Analyzed: {metadata.get('articles_count', 0)}")

    specialist_reports = result.get('specialist_reports', {})
    if specialist_reports:
        print(f"  Expert Specialists Consulted: {', '.join(specialist_reports.keys())}")

    # Show if advanced patterns were used
    if result.get('reflection_critique'):
        print(f"  Reflection Pattern: Used (self-critique applied)")
    if result.get('cot_reasoning', {}).get('steps'):
        cot_steps = len(result['cot_reasoning']['steps'])
        print(f"  Chain-of-Thought: Used ({cot_steps} reasoning steps)")

    # Confidence Assessment
    confidence_assessment = final_analysis.get('confidence_assessment', {})
    if confidence_assessment:
        confidence = confidence_assessment.get('overall_confidence', 0)
        print(f"  Analysis Confidence: {confidence:.0%}")

    # Errors/Warnings
    if result.get('errors'):
        print(f"\nWARNINGS ({len(result['errors'])}):")
        for error in result['errors'][:3]:
            print(f"  - {error}")

    print("\n" + "="*80)


def save_result(result: dict, output_file: str):
    """
    Save analysis result to file.
    
    Args:
        result: Analysis result dictionary
        output_file: Output file path
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"\nFull results saved to: {output_file}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Supply Chain Risk Assessment Multi-Agent System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Production mode (auto-run)
  python main.py --query "Tesla factory fire impact on production"
  
  # Development mode (human-in-the-loop)
  python main.py --query "Port congestion in Los Angeles" --dev
  
  # Save output to file
  python main.py --query "Chip shortage semiconductor industry" --output results.json
  
  # View memory statistics
  python main.py --memory-stats
        """
    )
    
    parser.add_argument(
        '--query', '-q',
        type=str,
        help='Supply chain risk query to analyze'
    )
    
    parser.add_argument(
        '--dev', '--development',
        action='store_true',
        help='Enable development mode with human-in-the-loop'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        help='Save full results to JSON file'
    )
    
    parser.add_argument(
        '--memory-stats',
        action='store_true',
        help='Show memory system statistics'
    )
    
    parser.add_argument(
        '--metrics',
        action='store_true',
        help='Show metrics summary'
    )
    
    parser.add_argument(
        '--log-level',
        type=str,
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level'
    )
    
    parser.add_argument(
        '--enable-reflection',
        action='store_true',
        default=True,  # Enabled by default for testing
        help='Enable reflection pattern (enabled by default)'
    )
    
    parser.add_argument(
        '--disable-reflection',
        action='store_true',
        help='Disable reflection pattern'
    )
    
    parser.add_argument(
        '--enable-cot',
        action='store_true',
        default=True,  # Enabled by default for testing
        help='Enable chain-of-thought pattern (enabled by default)'
    )
    
    parser.add_argument(
        '--disable-cot',
        action='store_true',
        help='Disable chain-of-thought pattern'
    )

    parser.add_argument(
        '--rl-patterns',
        action='store_true',
        help='Use RL (Q-learning) to automatically select Reflection/CoT patterns (experimental)'
    )

    args = parser.parse_args()
    
    # Handle reflection/cot flags
    enable_reflection = args.enable_reflection and not args.disable_reflection
    enable_cot = args.enable_cot and not args.disable_cot
    
    # Setup logging
    setup_logging(log_level=args.log_level, log_file='logs/supply_chain_risk.log')
    logger = get_logger(__name__)
    
    print_banner()
    
    # Initialize systems
    memory = MemorySystem()
    metrics = MetricsTracker()
    
    # Handle memory stats request
    if args.memory_stats:
        stats = memory.get_statistics()
        print("\nMEMORY STATISTICS:")
        print(json.dumps(stats, indent=2))
        print(f"\nRecent Queries: {len(memory.get_recent_queries())}")
        return
    
    # Handle metrics request
    if args.metrics:
        summary = metrics.get_combined_summary()
        print("\nMETRICS SUMMARY:")
        print(json.dumps(summary, indent=2))
        return
    
    # Require query for analysis
    if not args.query:
        parser.print_help()
        print("\nERROR: --query is required for analysis")
        sys.exit(1)
    
    # Run analysis
    print(f"\nAnalyzing: {args.query}")
    if args.dev:
        print("Development mode: Human-in-the-loop enabled")
    if args.rl_patterns:
        print("RL Pattern Selection: ENABLED (Q-learning will decide Reflection/CoT)")
    else:
        if enable_reflection:
            print("Reflection pattern: ENABLED")
        if enable_cot:
            print("Chain-of-Thought pattern: ENABLED")
    print("\nRunning workflow...\n")

    try:
        result = run_workflow(
            query=args.query,
            enable_hitl=args.dev,
            enable_reflection=enable_reflection,
            enable_cot=enable_cot,
            use_rl_patterns=args.rl_patterns
        )
        
        # Store in memory
        memory.store_analysis(args.query, result)
        
        # Track metrics
        metrics.record_analysis(result)
        
        # Print summary
        print_analysis_summary(result)
        
        # Save to file if requested
        if args.output:
            save_result(result, args.output)
        
        # Save metrics
        metrics.save_metrics()
        
        logger.info("Analysis completed successfully")
        
    except KeyboardInterrupt:
        print("\n\nWARNING: Analysis interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)
        print(f"\nERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
