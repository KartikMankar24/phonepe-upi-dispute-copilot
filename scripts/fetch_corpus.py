"""Fetch, verify (SHA-256), log manifest, and chunk public PhonePe/UPI corpus sources."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from dataclasses import dataclass
from datetime import date
from typing import Any

import httpx

from src.config_loader import get_repo_root
from src.ingest.chunker import chunk_document


@dataclass(frozen=True)
class SourceSpec:
    doc_id: str
    title: str
    issuer: str
    authority_level: str
    effective_date: str
    url: str
    ext: str
    license_usage_note: str
    superseded_by: str = ""


CORPUS_SOURCES: list[SourceSpec] = [
    # --- Statute ---
    SourceSpec(
        "IN-DPDP-2023",
        "The Digital Personal Data Protection Act, 2023 (No. 22 of 2023)",
        "MeitY / Government of India",
        "statute",
        "2023-08-11",
        "https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf",
        "pdf",
        "Public Indian statute",
    ),
    # --- Regulator Circulars ---
    SourceSpec(
        "RBI-TAT-2019",
        "Harmonisation of Turn Around Time (TAT) and customer compensation for failed transactions (RBI/2019-20/67)",
        "Reserve Bank of India (RBI)",
        "regulator_circular",
        "2019-09-20",
        "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11693&Mode=0",
        "html",
        "Public RBI circular (DPSS.CO.PD No.629/02.01.014/2019-20)",
    ),
    SourceSpec(
        "RBI-LIAB-2017",
        "Customer Protection – Limiting Liability in Unauthorised Electronic Banking Transactions (RBI/2017-18/15)",
        "Reserve Bank of India (RBI)",
        "regulator_circular",
        "2017-07-06",
        "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11040&Mode=0",
        "html",
        "Public RBI circular (DBR.No.Leg.BC.78/09.07.005/2017-18)",
    ),
    SourceSpec(
        "RBI-PPI-LIAB-2019",
        "Customer Protection – Limiting Liability in Unauthorised Electronic Payment Transactions in PPIs (RBI/2018-19/101)",
        "Reserve Bank of India (RBI)",
        "regulator_circular",
        "2019-01-04",
        "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11446&Mode=0",
        "html",
        "Public RBI circular (DPSS.CO.PD.No.1417/02.14.006/2018-19)",
    ),
    SourceSpec(
        "RBI-PA-2020",
        "Guidelines on Regulation of Payment Aggregators and Payment Gateways (RBI/DPSS/2019-20/174)",
        "Reserve Bank of India (RBI)",
        "regulator_circular",
        "2020-03-17",
        "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=11822&Mode=0",
        "html",
        "Public RBI circular (DPSS.CO.PD.No.1810/02.14.008/2019-20)",
    ),
    SourceSpec(
        "US-REGE-1005-11",
        "12 CFR § 1005.11 — Procedures for resolving errors (CFPB Regulation E comparator)",
        "CFPB (via Cornell LII)",
        "regulator_circular",
        "2011-12-27",
        "https://www.law.cornell.edu/cfr/text/12/1005.11",
        "html",
        "US federal comparator",
    ),
    SourceSpec(
        "US-REGE-1005-6",
        "12 CFR § 1005.6 — Liability of consumer for unauthorized transfers (CFPB Regulation E comparator)",
        "CFPB (via Cornell LII)",
        "regulator_circular",
        "2011-12-27",
        "https://www.law.cornell.edu/cfr/text/12/1005.6",
        "html",
        "US federal comparator",
    ),
    # --- Network Rules ---
    SourceSpec(
        "NPCI-UPI-CIRCULARS",
        "NPCI UPI Circulars and UDIR Portal",
        "NPCI",
        "network_rule",
        "unknown",
        "https://www.npci.org.in/what-we-do/upi/circulars",
        "html",
        "Public portal (expected 403 -> UNVERIFIED if blocked)",
    ),
    # --- PhonePe Public Terms & Grievance Policies ---
    SourceSpec("PP-TERMS", "PhonePe Terms & Conditions", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/terms-conditions/", "html", "Public company policy"),
    SourceSpec("PP-TERMS-UPI", "PhonePe UPI Terms & Conditions", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/terms-conditions/upi/", "html", "Public company policy"),
    SourceSpec("PP-TERMS-WALLET", "PhonePe Wallet Terms & Conditions", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/terms-conditions/wallet/", "html", "Public company policy"),
    SourceSpec("PP-TERMS-AUTOPAY", "PhonePe AutoPay Terms & Conditions", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/terms-conditions/autopay", "html", "Public company policy"),
    SourceSpec("PP-TERMS-GENERAL", "PhonePe General Terms & Conditions", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/terms-conditions/general", "html", "Public company policy"),
    SourceSpec("PP-TERMS-CARDS", "PhonePe Debit/Credit Terms & Conditions", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/terms-conditions/debit-credit", "html", "Public company policy"),
    SourceSpec("PP-TERMS-REWARDS", "PhonePe Gifts & Rewards Terms", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/terms-conditions/gifts-rewards", "html", "Public company policy"),
    SourceSpec("PP-GRIEVANCE", "PhonePe Grievance Redressal Policy", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/grievance-policy/", "html", "Public company policy"),
    SourceSpec("PP-PRIVACY", "PhonePe Privacy Policy", "PhonePe", "company_policy", "2026-12-21", "https://www.phonepe.com/privacy-policy/", "html", "Public company policy"),
]


def run_fetch_and_chunk(dry_run: bool = False) -> dict[str, Any]:
    root = get_repo_root()
    raw_dir = root / "data" / "raw"
    processed_dir = root / "data" / "processed"
    manifest_path = root / "data" / "sources_manifest.csv"
    chunks_path = processed_dir / "chunks.jsonl"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    if dry_run:
        for src in CORPUS_SOURCES:
            print(f"[DRY-RUN] {src.doc_id:20s} -> {src.url}")
        return {"total": len(CORPUS_SOURCES)}

    today = date.today().isoformat()
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    manifest_rows: list[dict[str, str]] = []
    all_chunks: list[dict[str, Any]] = []
    verified = unverified = 0

    with httpx.Client(follow_redirects=True, timeout=25.0, headers=headers) as client:
        for src in CORPUS_SOURCES:
            raw_file = raw_dir / f"{src.doc_id}.{src.ext}"
            status = "UNVERIFIED"
            sha = ""
            note = src.license_usage_note
            try:
                resp = client.get(src.url)
                if resp.status_code == 200 and len(resp.content) > 500:
                    if src.ext == "pdf" and not resp.content.startswith(b"%PDF"):
                        unverified += 1
                        note += " | Non-PDF content"
                    else:
                        raw_file.write_bytes(resp.content)
                        sha = hashlib.sha256(resp.content).hexdigest()
                        doc_chunks = [
                            c for c in chunk_document(
                                file_path=raw_file,
                                doc_id=src.doc_id,
                                authority_level=src.authority_level,
                                effective_date=src.effective_date,
                                superseded_by=src.superseded_by,
                            )
                            if c.token_estimate >= 25
                        ]
                        if doc_chunks:
                            all_chunks.extend(c.to_dict() for c in doc_chunks)
                            status = "VERIFIED"
                            verified += 1
                            print(f"[VERIFIED]   {src.doc_id:20s} chunks={len(doc_chunks):4d} sha={sha[:10]}")
                        else:
                            unverified += 1
                            note += " | Parsed 0 chunks"
                            print(f"[UNVERIFIED] {src.doc_id:20s} 0 chunks")
                else:
                    unverified += 1
                    note += f" | HTTP {resp.status_code}"
                    print(f"[UNVERIFIED] {src.doc_id:20s} HTTP {resp.status_code}")
            except httpx.HTTPError as exc:
                unverified += 1
                note += f" | {type(exc).__name__}"
                print(f"[UNVERIFIED] {src.doc_id:20s} {type(exc).__name__}")

            manifest_rows.append({
                "doc_id": src.doc_id,
                "title": src.title,
                "issuer": src.issuer,
                "authority_level": src.authority_level,
                "effective_date": src.effective_date,
                "url": src.url,
                "retrieved_on": today,
                "sha256": sha,
                "license_usage_note": note,
                "status": status,
            })

    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest_rows[0].keys()))
        w.writeheader()
        w.writerows(manifest_rows)

    with chunks_path.open("w", encoding="utf-8", newline="\n") as f:
        for ch in all_chunks:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")

    summary = {"total": len(CORPUS_SOURCES), "verified": verified, "unverified": unverified, "chunks": len(all_chunks)}
    print("SUMMARY:", json.dumps(summary, indent=2))
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run_fetch_and_chunk(dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
