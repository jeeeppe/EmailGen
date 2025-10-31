#!/usr/bin/env python3
"""
EmailGen Results Aggregator
Collects and analyzes results from all email providers
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import pandas as pd
from tabulate import tabulate

class ResultsAggregator:
    def __init__(self, providers_dir: str = "/app/providers", reports_dir: str = "/app/reports"):
        self.providers_dir = Path(providers_dir)
        self.reports_dir = Path(reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.results = []
        self.summary = {}

    def collect_results(self) -> List[Dict[str, Any]]:
        """Collect all provider results"""
        providers = ["protonmail", "atomicmail", "tmail", "guerrillamail", "mailinator"]

        for provider in providers:
            result_file = self.providers_dir / provider / "result.json"

            if result_file.exists():
                try:
                    with open(result_file, 'r') as f:
                        result = json.load(f)
                        self.results.append(result)
                        print(f"✓ Collected results from {provider}")
                except json.JSONDecodeError as e:
                    print(f"✗ Error reading {provider} results: {e}")
            else:
                print(f"✗ No results found for {provider}")

        return self.results

    def analyze_results(self) -> Dict[str, Any]:
        """Analyze collected results"""
        if not self.results:
            print("No results to analyze")
            return {}

        # Convert to DataFrame for analysis
        df = pd.DataFrame(self.results)

        # Basic statistics
        self.summary = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "total_providers": len(self.results),
            "providers_tested": df['provider'].tolist(),
            "successful_signups": df[df['account_identifier'].notna()]['provider'].tolist(),
            "failed_signups": df[df['account_identifier'].isna()]['provider'].tolist(),
            "captcha_encountered": df[df['encountered'].apply(lambda x: x.get('captcha', False) if isinstance(x, dict) else False)]['provider'].tolist(),
            "sms_required": df[df['encountered'].apply(lambda x: x.get('sms_required', False) if isinstance(x, dict) else False)]['provider'].tolist(),
            "verification_received": df[df['verification_received'] == True]['provider'].tolist(),
            "sending_supported": df[df['sending_supported'] == True]['provider'].tolist(),
            "average_signup_time": round(df['signup_duration_sec'].mean(), 2) if df['signup_duration_sec'].notna().any() else 0,
            "total_errors": sum(len(r.get('errors', [])) for r in self.results),
        }

        # Provider type breakdown
        type_counts = df['type'].value_counts().to_dict()
        self.summary['provider_types'] = type_counts

        # Success rate
        success_rate = (len(self.summary['successful_signups']) / len(self.results)) * 100
        self.summary['success_rate'] = f"{success_rate:.1f}%"

        return self.summary

    def generate_report(self) -> str:
        """Generate detailed report"""
        report_lines = []
        report_lines.append("=" * 60)
        report_lines.append("        EmailGen Execution Report")
        report_lines.append("=" * 60)
        report_lines.append(f"Generated: {self.summary.get('timestamp', 'N/A')}")
        report_lines.append("")

        # Summary Section
        report_lines.append("SUMMARY")
        report_lines.append("-" * 30)
        report_lines.append(f"Providers Tested: {self.summary.get('total_providers', 0)}")
        report_lines.append(f"Success Rate: {self.summary.get('success_rate', 'N/A')}")
        report_lines.append(f"Average Signup Time: {self.summary.get('average_signup_time', 0):.2f} seconds")
        report_lines.append(f"Total Errors: {self.summary.get('total_errors', 0)}")
        report_lines.append("")

        # Provider Types
        report_lines.append("PROVIDER TYPES")
        report_lines.append("-" * 30)
        for ptype, count in self.summary.get('provider_types', {}).items():
            report_lines.append(f"  {ptype}: {count}")
        report_lines.append("")

        # Successful Signups
        report_lines.append("SUCCESSFUL SIGNUPS")
        report_lines.append("-" * 30)
        for provider in self.summary.get('successful_signups', []):
            # Find the account identifier
            result = next((r for r in self.results if r['provider'] == provider), {})
            email = result.get('account_identifier', 'N/A')
            report_lines.append(f"  ✓ {provider}: {email}")
        report_lines.append("")

        # Failed Signups
        if self.summary.get('failed_signups'):
            report_lines.append("FAILED SIGNUPS")
            report_lines.append("-" * 30)
            for provider in self.summary['failed_signups']:
                result = next((r for r in self.results if r['provider'] == provider), {})
                errors = result.get('errors', ['Unknown error'])
                report_lines.append(f"  ✗ {provider}: {', '.join(errors)}")
            report_lines.append("")

        # Challenges Encountered
        report_lines.append("CHALLENGES ENCOUNTERED")
        report_lines.append("-" * 30)
        if self.summary.get('captcha_encountered'):
            report_lines.append(f"  CAPTCHA: {', '.join(self.summary['captcha_encountered'])}")
        if self.summary.get('sms_required'):
            report_lines.append(f"  SMS Required: {', '.join(self.summary['sms_required'])}")
        report_lines.append("")

        # Detailed Provider Table
        report_lines.append("DETAILED PROVIDER RESULTS")
        report_lines.append("-" * 30)

        # Create table data
        table_data = []
        for result in self.results:
            table_data.append([
                result.get('provider', 'N/A'),
                result.get('type', 'N/A'),
                '✓' if result.get('account_identifier') else '✗',
                '✓' if result.get('encountered', {}).get('captcha') else '✗',
                '✓' if result.get('verification_received') else '✗',
                '✓' if result.get('sending_supported') else '✗',
                f"{result.get('signup_duration_sec', 0):.1f}s"
            ])

        headers = ["Provider", "Type", "Success", "CAPTCHA", "Verified", "Sending", "Time"]
        table = tabulate(table_data, headers=headers, tablefmt="grid")
        report_lines.append(table)
        report_lines.append("")

        # Notes Section
        report_lines.append("PROVIDER NOTES")
        report_lines.append("-" * 30)
        for result in self.results:
            if result.get('notes'):
                report_lines.append(f"{result['provider']}: {result['notes']}")
        report_lines.append("")

        report_lines.append("=" * 60)
        report_lines.append("          End of Report")
        report_lines.append("=" * 60)

        return "\n".join(report_lines)

    def save_reports(self):
        """Save reports in multiple formats"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save JSON summary
        json_file = self.reports_dir / f"summary_{timestamp}.json"
        with open(json_file, 'w') as f:
            json.dump(self.summary, f, indent=2)
        print(f"✓ JSON summary saved to {json_file}")

        # Save detailed text report
        text_report = self.generate_report()
        text_file = self.reports_dir / f"report_{timestamp}.txt"
        with open(text_file, 'w') as f:
            f.write(text_report)
        print(f"✓ Text report saved to {text_file}")

        # Save CSV for further analysis
        if self.results:
            df = pd.DataFrame(self.results)
            csv_file = self.reports_dir / f"results_{timestamp}.csv"
            df.to_csv(csv_file, index=False)
            print(f"✓ CSV data saved to {csv_file}")

        # Save latest symlinks
        latest_json = self.reports_dir / "latest_summary.json"
        latest_text = self.reports_dir / "latest_report.txt"
        latest_csv = self.reports_dir / "latest_results.csv"

        # Remove old symlinks if they exist
        for link in [latest_json, latest_text, latest_csv]:
            if link.is_symlink():
                link.unlink()

        # Create new symlinks
        latest_json.symlink_to(json_file.name)
        latest_text.symlink_to(text_file.name)
        if self.results:
            latest_csv.symlink_to(csv_file.name)

    def print_summary(self):
        """Print summary to console"""
        print("\n" + "=" * 60)
        print("        EXECUTION SUMMARY")
        print("=" * 60)
        print(f"Success Rate: {self.summary.get('success_rate', 'N/A')}")
        print(f"Providers Tested: {self.summary.get('total_providers', 0)}")
        print(f"Successful: {len(self.summary.get('successful_signups', []))}")
        print(f"Failed: {len(self.summary.get('failed_signups', []))}")
        print(f"Average Time: {self.summary.get('average_signup_time', 0):.2f}s")
        print("=" * 60)

def main():
    """Main execution"""
    # Allow custom directories via environment variables
    providers_dir = os.getenv('PROVIDERS_DIR', '/app/providers')
    reports_dir = os.getenv('REPORTS_DIR', '/app/reports')

    # If running locally, use relative paths
    if not os.path.exists(providers_dir) and os.path.exists('./providers'):
        providers_dir = './providers'
        reports_dir = './reports'

    print("EmailGen Results Aggregator")
    print("-" * 30)

    aggregator = ResultsAggregator(providers_dir, reports_dir)

    # Collect results
    print("\nCollecting results...")
    aggregator.collect_results()

    if not aggregator.results:
        print("No results found. Exiting.")
        sys.exit(1)

    # Analyze results
    print("\nAnalyzing results...")
    aggregator.analyze_results()

    # Generate and save reports
    print("\nGenerating reports...")
    aggregator.save_reports()

    # Print summary
    aggregator.print_summary()

    # Print full report
    print("\nDETAILED REPORT")
    print("-" * 30)
    print(aggregator.generate_report())

if __name__ == "__main__":
    main()