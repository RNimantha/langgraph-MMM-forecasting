#!/usr/bin/env python3
"""Quick demo script for MMM API endpoints."""

import json
import requests
from pathlib import Path

BASE_URL = "http://localhost:8000"

def print_json(data, title=""):
    """Pretty print JSON data."""
    if title:
        print(f"\n{'='*60}")
        print(f"{title}")
        print('='*60)
    print(json.dumps(data, indent=2))

def main():
    print("🚀 MMM API Demo Script")
    print("="*60)
    
    # Use the sample data file
    csv_path = str(Path(__file__).parent.parent / "MM_model" / "sample_marketing_data.csv")
    
    print(f"\n📁 Using sample data: {csv_path}")
    
    # Step 1: Load data
    print("\n📊 Step 1: Loading marketing data...")
    load_payload = {
        "csv_path": csv_path,
        "mapping": {
            "date": "Week",
            "kpi": "Revenue",
            "channels": {
                "google": {
                    "spend": "Google_Spend",
                    "impressions": "Google_Impressions"
                },
                "facebook": {
                    "spend": "Facebook_Spend",
                    "clicks": "Facebook_Clicks"
                },
                "tv": {
                    "spend": "TV_Spend"
                }
            },
            "controls": ["Price", "Promo", "Holiday"]
        },
        "persist_to_disk": True
    }
    
    response = requests.post(f"{BASE_URL}/mmm/load-data", json=load_payload)
    
    if response.status_code != 201:
        print(f"❌ Error loading data: {response.json()}")
        return
    
    load_result = response.json()
    dataset_id = load_result["dataset_id"]
    print_json(load_result, "✅ Data Loaded Successfully")
    
    # Step 2: Run MMM
    print("\n🔬 Step 2: Running Meridian MMM model...")
    run_payload = {
        "dataset_id": dataset_id,
        "config": {
            "max_iter": 1000,
            "seed": 42
        },
        "use_cache": True
    }
    
    response = requests.post(f"{BASE_URL}/mmm/run", json=run_payload)
    
    if response.status_code != 202:
        print(f"❌ Error running MMM: {response.json()}")
        return
    
    run_result = response.json()
    job_id = run_result["job_id"]
    print_json(run_result, "✅ MMM Job Started")
    
    # Step 3: Check status
    print("\n⏳ Step 3: Checking job status...")
    response = requests.get(f"{BASE_URL}/mmm/status/{job_id}")
    status_result = response.json()
    print_json(status_result, "📊 Job Status")
    
    # Step 4: Get results
    print("\n📈 Step 4: Fetching results...")
    response = requests.get(f"{BASE_URL}/mmm/results/{job_id}")
    
    if response.status_code != 200:
        print(f"❌ Error getting results: {response.json()}")
        return
    
    results = response.json()
    
    # Display summary
    print(f"\n{'='*60}")
    print("📝 SUMMARY")
    print('='*60)
    print(results["summary"])
    
    # Display contribution table
    print(f"\n{'='*60}")
    print("💰 CHANNEL CONTRIBUTIONS")
    print('='*60)
    for channel in results["mmm"]["contribution_table"]:
        print(f"  {channel['channel'].upper():15} | "
              f"Contrib: ${channel['contribution']:>10,.2f} | "
              f"ROI: {channel['roi']:>6.2f} | "
              f"mROI: {channel.get('mroi', 0) or 0:>6.2f}")
    
    # Display fit metrics
    print(f"\n{'='*60}")
    print("📊 MODEL FIT METRICS")
    print('='*60)
    for metric, value in results["mmm"]["fit_metrics"].items():
        print(f"  {metric:15}: {value:.4f}")
    
    # Display metadata
    print(f"\n{'='*60}")
    print("ℹ️  METADATA")
    print('='*60)
    metadata = results["metadata"]
    print(f"  Model: {metadata['model']}")
    print(f"  Dataset ID: {metadata['dataset_id']}")
    print(f"  Job ID: {metadata['job_id']}")
    print(f"  Cache Hit: {metadata['cache_hit']}")
    print(f"  Latency: {metadata['latency_ms']:.2f}ms")
    
    print(f"\n{'='*60}")
    print("✅ Demo completed successfully!")
    print('='*60)
    print(f"\n💡 Tip: Results are saved to MM_model/outputs/{job_id}.json")
    print(f"📊 Tip: Visualize with Plotly using results['viz']['plotly_spec']")
    print()

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to server")
        print("   Make sure the server is running: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"\n❌ Error: {e}")
