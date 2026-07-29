"""
JobTracker — Scraping Engine (python-jobspy wrapper)
"""

import logging
import time
from typing import Optional

import pandas as pd

from config import (
    DEFAULT_DELAY,
    DEFAULT_HOURS_OLD,
    DEFAULT_LOCATION,
    DEFAULT_MAX_RESULTS,
    DEFAULT_SITES,
)

logger = logging.getLogger(__name__)


def scrape_company_jobs(
    search_term: str,
    location: str = DEFAULT_LOCATION,
    site_names: list[str] | None = None,
    hours_old: int = DEFAULT_HOURS_OLD,
    results_wanted: int = DEFAULT_MAX_RESULTS,
    job_type: str | None = None,
    is_remote: bool = False,
    company_filter: list[str] | None = None,
    delay_seconds: float = DEFAULT_DELAY,
) -> pd.DataFrame:
    """
    Scrape job listings using python-jobspy.

    Parameters
    ----------
    search_term : str
        Keywords to search for (e.g., "Backend Developer Python").
    location : str
        Geographic filter.
    site_names : list[str]
        Sites to scrape (e.g., ["linkedin", "indeed"]).
    hours_old : int
        Only fetch jobs posted within this many hours.
    results_wanted : int
        Maximum number of results per site.
    job_type : str | None
        One of "fulltime", "parttime", "contract", "internship", or None.
    is_remote : bool
        Filter for remote jobs only.
    company_filter : list[str] | None
        If given, keep only rows whose company column contains one of these strings.
    delay_seconds : float
        Delay between API calls (rate limiting).

    Returns
    -------
    pd.DataFrame
        Normalized job listings.
    """
    from jobspy import scrape_jobs  # lazy import to keep module loadable

    if site_names is None:
        site_names = DEFAULT_SITES

    try:
        kwargs = {
            "site_name": site_names,
            "search_term": search_term,
            "location": location,
            "results_wanted": results_wanted,
            "hours_old": hours_old,
            "is_remote": is_remote,
        }
        if job_type:
            kwargs["job_type"] = job_type

        logger.info(
            "Scraping: term=%r  location=%r  sites=%r  hours_old=%d",
            search_term, location, site_names, hours_old,
        )

        df = scrape_jobs(**kwargs)

        if df.empty:
            logger.info("No results for search_term=%r", search_term)
            return pd.DataFrame()

        # Normalize columns — keep only what we need
        col_map = {
            "id": "id",
            "title": "title",
            "company_name": "company",
            "company": "company",
            "location": "location",
            "job_url": "job_url",
            "date_posted": "date_posted",
            "description": "description",
            "site": "site",
            "job_type": "job_type",
            "is_remote": "is_remote",
            "min_amount": "min_amount",
            "max_amount": "max_amount",
        }
        # Rename columns that exist
        rename = {k: v for k, v in col_map.items() if k in df.columns and k != v}
        df = df.rename(columns=rename)

        # Filter by company if requested
        if company_filter and "company" in df.columns:
            pattern = "|".join(
                [c.strip().lower() for c in company_filter if c.strip()]
            )
            if pattern:
                mask = df["company"].fillna("").str.lower().str.contains(
                    pattern, regex=True
                )
                df = df[mask]

        # Keep only mapped target columns that exist
        target_cols = list(set(col_map.values()))
        existing_targets = [c for c in target_cols if c in df.columns]
        df = df[existing_targets].copy()

        time.sleep(delay_seconds)
        return df

    except Exception as e:
        logger.error("Scrape failed for term=%r: %s", search_term, e)
        return pd.DataFrame()


def run_full_scrape(
    keywords: str,
    companies: list[str],
    location: str = DEFAULT_LOCATION,
    site_names: list[str] | None = None,
    hours_old: int = DEFAULT_HOURS_OLD,
    results_wanted: int = DEFAULT_MAX_RESULTS,
    job_type: str | None = None,
    is_remote: bool = False,
    delay_seconds: float = DEFAULT_DELAY,
    progress_callback=None,
) -> tuple[pd.DataFrame, list[str]]:
    """
    Run a full scrape across all target companies.

    - If keywords is empty, searches just by company name.
    - If keywords is provided, searches "keywords company_name" and then
      post-filters to only keep jobs whose title contains the keyword.

    Returns
    -------
    tuple[pd.DataFrame, list[str]]
        (consolidated DataFrame, list of error messages)
    """
    all_dfs: list[pd.DataFrame] = []
    errors: list[str] = []

    # If no companies, just do a general search with keywords
    if not companies:
        companies = [""]

    total = len(companies)

    for i, company in enumerate(companies):
        if progress_callback:
            progress_callback(i, total, company or "General")

        # Build search term
        if keywords and company:
            search_term = f"{keywords} {company}"
        elif keywords:
            search_term = keywords
        else:
            # No keywords — search just the company name
            search_term = company

        if not search_term.strip():
            continue

        try:
            df = scrape_company_jobs(
                search_term=search_term,
                location=location,
                site_names=site_names,
                hours_old=hours_old,
                results_wanted=results_wanted,
                job_type=job_type,
                is_remote=is_remote,
                company_filter=[company] if company else None,
                delay_seconds=delay_seconds,
            )
            if not df.empty:
                all_dfs.append(df)
                logger.info(
                    "Company %r: found %d jobs", company or "General", len(df)
                )
        except Exception as e:
            error_msg = f"Error scraping '{company or 'General'}': {e}"
            logger.error(error_msg)
            errors.append(error_msg)

    if progress_callback:
        progress_callback(total, total, "Completado")

    if all_dfs:
        result = pd.concat(all_dfs, ignore_index=True)
        # Remove duplicate URLs
        if "job_url" in result.columns:
            result = result.drop_duplicates(subset=["job_url"], keep="first")

        # Post-filter: if keywords were provided, keep only jobs
        # whose title contains at least one of the keywords
        if keywords.strip() and "title" in result.columns:
            kw_list = [kw.strip().lower() for kw in keywords.split(",") if kw.strip()]
            if kw_list:
                mask = result["title"].fillna("").str.lower().apply(
                    lambda title: any(kw in title for kw in kw_list)
                )
                result = result[mask]
                logger.info(
                    "Post-filter by keywords %r: %d jobs remaining",
                    kw_list, len(result),
                )

        return result, errors
    else:
        return pd.DataFrame(), errors
