#!/usr/bin/env python3
"""
MRF File Downloader

Downloads Machine Readable Files (MRFs) from payer URLs.
Handles large files (10GB+) with streaming and resume support.

Usage:
    python mrf_downloader.py --url "https://..." --output s3://bucket/bronze/
    python mrf_downloader.py --manifest manifest.json --output ./data/bronze/
"""

import argparse
import asyncio
import gzip
import hashlib
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, unquote

import aiohttp
import boto3
from botocore.config import Config
from tqdm import tqdm

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MRFDownloader:
    """Download MRF files with streaming and S3 upload support."""
    
    def __init__(
        self,
        output_path: str,
        chunk_size: int = 8 * 1024 * 1024,  # 8MB chunks
        max_concurrent: int = 3,
    ):
        self.output_path = output_path
        self.chunk_size = chunk_size
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)
        
        # Initialize S3 if needed
        if output_path.startswith("s3://"):
            self.use_s3 = True
            self.s3_client = boto3.client(
                's3',
                config=Config(
                    max_pool_connections=max_concurrent * 2,
                    retries={'max_attempts': 3}
                )
            )
            parsed = urlparse(output_path)
            self.s3_bucket = parsed.netloc
            self.s3_prefix = parsed.path.lstrip('/')
        else:
            self.use_s3 = False
            Path(output_path).mkdir(parents=True, exist_ok=True)
    
    def _generate_file_id(self, url: str) -> str:
        """Generate unique file ID from URL."""
        return hashlib.sha256(url.encode()).hexdigest()[:12]
    
    def _get_filename_from_url(self, url: str) -> str:
        """Extract filename from URL."""
        parsed = urlparse(url)
        filename = unquote(parsed.path.split('/')[-1])
        if not filename:
            filename = f"mrf_{self._generate_file_id(url)}.json.gz"
        return filename
    
    async def _download_to_local(
        self,
        session: aiohttp.ClientSession,
        url: str,
        payer: str,
    ) -> dict:
        """Download file to local filesystem."""
        file_id = self._generate_file_id(url)
        filename = self._get_filename_from_url(url)
        
        output_dir = Path(self.output_path) / "mrf" / f"payer={payer}" / f"file_id={file_id}"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / filename
        
        # Check for existing file
        if output_file.exists():
            logger.info(f"File already exists: {output_file}")
            return {
                "status": "skipped",
                "path": str(output_file),
                "reason": "already_exists"
            }
        
        # Download with progress
        async with session.get(url) as response:
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            with open(output_file, 'wb') as f:
                with tqdm(
                    total=total_size,
                    unit='B',
                    unit_scale=True,
                    desc=filename[:30],
                ) as pbar:
                    async for chunk in response.content.iter_chunked(self.chunk_size):
                        f.write(chunk)
                        pbar.update(len(chunk))
        
        # Save metadata
        metadata = {
            "source_url": url,
            "filename": filename,
            "file_id": file_id,
            "payer": payer,
            "downloaded_at": datetime.utcnow().isoformat(),
            "file_size_bytes": output_file.stat().st_size,
        }
        
        with open(output_dir / "metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return {
            "status": "success",
            "path": str(output_file),
            "size_bytes": output_file.stat().st_size,
        }
    
    async def _download_to_s3(
        self,
        session: aiohttp.ClientSession,
        url: str,
        payer: str,
    ) -> dict:
        """Stream download directly to S3 using multipart upload."""
        file_id = self._generate_file_id(url)
        filename = self._get_filename_from_url(url)
        
        s3_key = f"{self.s3_prefix}mrf/payer={payer}/file_id={file_id}/{filename}"
        
        # Check if file exists
        try:
            self.s3_client.head_object(Bucket=self.s3_bucket, Key=s3_key)
            logger.info(f"File already exists: s3://{self.s3_bucket}/{s3_key}")
            return {
                "status": "skipped",
                "path": f"s3://{self.s3_bucket}/{s3_key}",
                "reason": "already_exists"
            }
        except:
            pass
        
        # Initialize multipart upload
        mpu = self.s3_client.create_multipart_upload(
            Bucket=self.s3_bucket,
            Key=s3_key,
            ContentType='application/gzip' if filename.endswith('.gz') else 'application/json'
        )
        
        parts = []
        part_number = 1
        total_size = 0
        
        try:
            async with session.get(url) as response:
                response.raise_for_status()
                
                content_length = int(response.headers.get('content-length', 0))
                buffer = b''
                
                with tqdm(
                    total=content_length,
                    unit='B',
                    unit_scale=True,
                    desc=f"→ S3: {filename[:20]}",
                ) as pbar:
                    async for chunk in response.content.iter_chunked(1024 * 1024):  # 1MB
                        buffer += chunk
                        pbar.update(len(chunk))
                        
                        # Upload when buffer reaches chunk size (min 5MB for S3)
                        if len(buffer) >= self.chunk_size:
                            part = self.s3_client.upload_part(
                                Bucket=self.s3_bucket,
                                Key=s3_key,
                                UploadId=mpu['UploadId'],
                                PartNumber=part_number,
                                Body=buffer
                            )
                            parts.append({
                                'PartNumber': part_number,
                                'ETag': part['ETag']
                            })
                            total_size += len(buffer)
                            buffer = b''
                            part_number += 1
                    
                    # Upload remaining buffer
                    if buffer:
                        part = self.s3_client.upload_part(
                            Bucket=self.s3_bucket,
                            Key=s3_key,
                            UploadId=mpu['UploadId'],
                            PartNumber=part_number,
                            Body=buffer
                        )
                        parts.append({
                            'PartNumber': part_number,
                            'ETag': part['ETag']
                        })
                        total_size += len(buffer)
            
            # Complete multipart upload
            self.s3_client.complete_multipart_upload(
                Bucket=self.s3_bucket,
                Key=s3_key,
                UploadId=mpu['UploadId'],
                MultipartUpload={'Parts': parts}
            )
            
            # Save metadata
            metadata = {
                "source_url": url,
                "filename": filename,
                "file_id": file_id,
                "payer": payer,
                "downloaded_at": datetime.utcnow().isoformat(),
                "file_size_bytes": total_size,
            }
            
            metadata_key = f"{self.s3_prefix}mrf/payer={payer}/file_id={file_id}/metadata.json"
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=metadata_key,
                Body=json.dumps(metadata, indent=2),
                ContentType='application/json'
            )
            
            return {
                "status": "success",
                "path": f"s3://{self.s3_bucket}/{s3_key}",
                "size_bytes": total_size,
            }
            
        except Exception as e:
            # Abort multipart upload on failure
            self.s3_client.abort_multipart_upload(
                Bucket=self.s3_bucket,
                Key=s3_key,
                UploadId=mpu['UploadId']
            )
            raise
    
    async def download_file(
        self,
        url: str,
        payer: str = "unknown",
    ) -> dict:
        """Download a single MRF file."""
        async with self.semaphore:
            logger.info(f"Downloading: {url[:80]}...")
            
            connector = aiohttp.TCPConnector(limit=10)
            timeout = aiohttp.ClientTimeout(total=3600)  # 1 hour timeout
            
            async with aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={
                    "User-Agent": "MRF-Pipeline/1.0 (Healthcare Price Transparency)"
                }
            ) as session:
                try:
                    if self.use_s3:
                        result = await self._download_to_s3(session, url, payer)
                    else:
                        result = await self._download_to_local(session, url, payer)
                    
                    result["url"] = url
                    result["payer"] = payer
                    return result
                    
                except Exception as e:
                    logger.error(f"Download failed for {url}: {e}")
                    return {
                        "status": "error",
                        "url": url,
                        "payer": payer,
                        "error": str(e),
                    }
    
    async def download_from_manifest(self, manifest_path: str) -> list:
        """Download all files from a manifest JSON."""
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)
        
        tasks = []
        for entry in manifest:
            url = entry.get("file_url")
            payer = entry.get("reporting_entity", "unknown").lower().replace(" ", "_")
            
            if url:
                tasks.append(self.download_file(url, payer))
        
        results = await asyncio.gather(*tasks)
        return results


async def main_async(args):
    """Async main function."""
    downloader = MRFDownloader(
        output_path=args.output,
        max_concurrent=args.concurrent,
    )
    
    if args.url:
        result = await downloader.download_file(args.url, args.payer)
        results = [result]
    elif args.manifest:
        results = await downloader.download_from_manifest(args.manifest)
    else:
        raise ValueError("Must specify --url or --manifest")
    
    # Print summary
    print("\n" + "=" * 60)
    print("DOWNLOAD SUMMARY")
    print("=" * 60)
    
    success = [r for r in results if r["status"] == "success"]
    skipped = [r for r in results if r["status"] == "skipped"]
    errors = [r for r in results if r["status"] == "error"]
    
    print(f"✅ Downloaded: {len(success)}")
    print(f"⏭️  Skipped: {len(skipped)}")
    print(f"❌ Errors: {len(errors)}")
    
    if success:
        total_size = sum(r.get("size_bytes", 0) for r in success)
        print(f"📦 Total size: {total_size / 1024 / 1024 / 1024:.2f} GB")
    
    if errors:
        print("\nErrors:")
        for r in errors:
            print(f"  - {r['url'][:50]}...: {r['error']}")
    
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="Download MRF files"
    )
    parser.add_argument(
        "--url",
        help="Single URL to download"
    )
    parser.add_argument(
        "--manifest",
        help="JSON manifest file with URLs"
    )
    parser.add_argument(
        "--payer",
        default="unknown",
        help="Payer name (for single URL)"
    )
    parser.add_argument(
        "--output",
        default="./data/bronze/",
        help="Output path (local or s3://bucket/prefix/)"
    )
    parser.add_argument(
        "--concurrent",
        type=int,
        default=3,
        help="Max concurrent downloads"
    )
    
    args = parser.parse_args()
    
    if not args.url and not args.manifest:
        parser.error("Must specify --url or --manifest")
    
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
