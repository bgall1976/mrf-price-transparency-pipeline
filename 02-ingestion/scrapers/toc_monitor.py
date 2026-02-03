#!/usr/bin/env python3
"""
MRF Table of Contents Monitor

Monitors payer TOC files for new Machine Readable Files and triggers downloads.
The TOC is updated by payers typically monthly with links to their MRF files.

Usage:
    python toc_monitor.py --payer aetna --output s3://bucket/bronze/
    python toc_monitor.py --payer all --output ./data/bronze/
"""

import argparse
import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import boto3
import requests
import yaml
from tenacity import retry, stop_after_attempt, wait_exponential

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Payer TOC configurations
PAYER_CONFIGS = {
    "aetna": {
        "name": "Aetna",
        "toc_url": "https://health1.aetna.com/app/public/transparency-in-coverage/index.json",
        "parser": "standard_cms",
    },
    "united": {
        "name": "UnitedHealthcare", 
        "toc_url": "https://transparency-in-coverage.uhc.com/api/v1/uhc/blobs/",
        "parser": "uhc_custom",
    },
    "cigna": {
        "name": "Cigna",
        "toc_url": "https://www.cigna.com/static/www-cigna-com/docs/transparency-in-coverage/",
        "parser": "standard_cms",
    },
    "anthem": {
        "name": "Anthem",
        "toc_url": "https://antm-pt-prod-dataz-nogbd-nophi-us-east1.s3.amazonaws.com/anthem/",
        "parser": "anthem_s3",
    },
    "humana": {
        "name": "Humana",
        "toc_url": "https://developers.humana.com/transparency-in-coverage/api/v1/",
        "parser": "humana_api",
    },
}


class TOCMonitor:
    """Monitor MRF Table of Contents files for changes."""
    
    def __init__(self, output_path: str, state_file: str = "toc_state.json"):
        self.output_path = output_path
        self.state_file = state_file
        self.state = self._load_state()
        
        # Initialize S3 client if output is S3
        if output_path.startswith("s3://"):
            self.s3_client = boto3.client('s3')
            self.use_s3 = True
        else:
            self.use_s3 = False
            Path(output_path).mkdir(parents=True, exist_ok=True)
    
    def _load_state(self) -> dict:
        """Load previous state to detect changes."""
        if Path(self.state_file).exists():
            with open(self.state_file, 'r') as f:
                return json.load(f)
        return {"payers": {}, "last_run": None}
    
    def _save_state(self):
        """Save current state."""
        self.state["last_run"] = datetime.utcnow().isoformat()
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def _fetch_toc(self, url: str) -> dict:
        """Fetch TOC with retry logic."""
        logger.info(f"Fetching TOC from {url}")
        
        headers = {
            "User-Agent": "MRF-Pipeline/1.0 (Healthcare Price Transparency Research)",
            "Accept": "application/json",
        }
        
        response = requests.get(url, headers=headers, timeout=60)
        response.raise_for_status()
        
        return response.json()
    
    def _compute_hash(self, data: dict) -> str:
        """Compute hash of TOC data to detect changes."""
        return hashlib.sha256(
            json.dumps(data, sort_keys=True).encode()
        ).hexdigest()[:16]
    
    def _parse_standard_cms(self, toc_data: dict) -> list:
        """Parse standard CMS TOC format."""
        files = []
        
        reporting_entity = toc_data.get("reporting_entity_name", "Unknown")
        
        for file_entry in toc_data.get("reporting_structure", []):
            for plan in file_entry.get("reporting_plans", []):
                for location in file_entry.get("in_network_files", []):
                    files.append({
                        "reporting_entity": reporting_entity,
                        "plan_name": plan.get("plan_name"),
                        "plan_id": plan.get("plan_id"),
                        "plan_market_type": plan.get("plan_market_type"),
                        "file_url": location.get("location"),
                        "file_description": location.get("description", ""),
                    })
        
        return files
    
    def _save_toc_locally(self, payer: str, toc_data: dict, files: list):
        """Save TOC data to local filesystem."""
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        output_dir = Path(self.output_path) / "toc" / f"payer={payer}" / f"date={date_str}"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save raw TOC
        with open(output_dir / "toc_raw.json", 'w') as f:
            json.dump(toc_data, f, indent=2)
        
        # Save parsed file list
        with open(output_dir / "file_manifest.json", 'w') as f:
            json.dump(files, f, indent=2)
        
        logger.info(f"Saved TOC to {output_dir}")
        return str(output_dir)
    
    def _save_toc_s3(self, payer: str, toc_data: dict, files: list):
        """Save TOC data to S3."""
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        
        # Parse S3 bucket and prefix
        parsed = urlparse(self.output_path)
        bucket = parsed.netloc
        prefix = parsed.path.lstrip('/')
        
        # Save raw TOC
        toc_key = f"{prefix}toc/payer={payer}/date={date_str}/toc_raw.json"
        self.s3_client.put_object(
            Bucket=bucket,
            Key=toc_key,
            Body=json.dumps(toc_data, indent=2),
            ContentType="application/json"
        )
        
        # Save file manifest
        manifest_key = f"{prefix}toc/payer={payer}/date={date_str}/file_manifest.json"
        self.s3_client.put_object(
            Bucket=bucket,
            Key=manifest_key,
            Body=json.dumps(files, indent=2),
            ContentType="application/json"
        )
        
        logger.info(f"Saved TOC to s3://{bucket}/{toc_key}")
        return f"s3://{bucket}/{toc_key}"
    
    def monitor_payer(self, payer_id: str) -> dict:
        """Monitor a single payer's TOC."""
        if payer_id not in PAYER_CONFIGS:
            raise ValueError(f"Unknown payer: {payer_id}. Available: {list(PAYER_CONFIGS.keys())}")
        
        config = PAYER_CONFIGS[payer_id]
        logger.info(f"Monitoring {config['name']} TOC...")
        
        result = {
            "payer": payer_id,
            "payer_name": config["name"],
            "timestamp": datetime.utcnow().isoformat(),
            "status": "unchanged",
            "files_found": 0,
            "new_files": 0,
        }
        
        try:
            # Fetch TOC
            toc_data = self._fetch_toc(config["toc_url"])
            
            # Check for changes
            current_hash = self._compute_hash(toc_data)
            previous_hash = self.state["payers"].get(payer_id, {}).get("hash")
            
            if current_hash != previous_hash:
                result["status"] = "changed" if previous_hash else "new"
                logger.info(f"TOC changed for {config['name']}")
                
                # Parse files based on payer format
                if config["parser"] == "standard_cms":
                    files = self._parse_standard_cms(toc_data)
                else:
                    # Add custom parsers here
                    files = self._parse_standard_cms(toc_data)
                
                result["files_found"] = len(files)
                
                # Detect new files
                previous_urls = set(
                    self.state["payers"].get(payer_id, {}).get("file_urls", [])
                )
                current_urls = {f["file_url"] for f in files if f.get("file_url")}
                new_urls = current_urls - previous_urls
                result["new_files"] = len(new_urls)
                
                # Save TOC
                if self.use_s3:
                    result["output_path"] = self._save_toc_s3(payer_id, toc_data, files)
                else:
                    result["output_path"] = self._save_toc_locally(payer_id, toc_data, files)
                
                # Update state
                self.state["payers"][payer_id] = {
                    "hash": current_hash,
                    "last_checked": datetime.utcnow().isoformat(),
                    "file_count": len(files),
                    "file_urls": list(current_urls),
                }
            else:
                logger.info(f"No changes for {config['name']}")
                
        except Exception as e:
            logger.error(f"Error monitoring {config['name']}: {e}")
            result["status"] = "error"
            result["error"] = str(e)
        
        return result
    
    def monitor_all(self) -> list:
        """Monitor all configured payers."""
        results = []
        for payer_id in PAYER_CONFIGS:
            result = self.monitor_payer(payer_id)
            results.append(result)
        
        self._save_state()
        return results


def main():
    parser = argparse.ArgumentParser(
        description="Monitor MRF Table of Contents files"
    )
    parser.add_argument(
        "--payer",
        choices=list(PAYER_CONFIGS.keys()) + ["all"],
        default="all",
        help="Payer to monitor (or 'all')"
    )
    parser.add_argument(
        "--output",
        default="./data/bronze/",
        help="Output path (local or s3://bucket/prefix/)"
    )
    parser.add_argument(
        "--state-file",
        default="toc_state.json",
        help="State file for tracking changes"
    )
    
    args = parser.parse_args()
    
    monitor = TOCMonitor(
        output_path=args.output,
        state_file=args.state_file
    )
    
    if args.payer == "all":
        results = monitor.monitor_all()
    else:
        results = [monitor.monitor_payer(args.payer)]
    
    # Print summary
    print("\n" + "=" * 60)
    print("TOC MONITORING SUMMARY")
    print("=" * 60)
    
    for r in results:
        status_icon = "✅" if r["status"] in ["unchanged", "new", "changed"] else "❌"
        print(f"{status_icon} {r['payer_name']}: {r['status']}")
        if r.get("files_found"):
            print(f"   Files: {r['files_found']} total, {r['new_files']} new")
        if r.get("error"):
            print(f"   Error: {r['error']}")
    
    print("=" * 60)


if __name__ == "__main__":
    main()
