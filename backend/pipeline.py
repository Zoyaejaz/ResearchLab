
import re
import logging
import time

from groq import RateLimitError

from tools import web_search, scrape_url

from agents import (
    writer_chain,
    critic_chain,
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def update_progress(progress_callback, progress, message, current_step):
    """Send progress updates to the frontend."""

    if progress_callback is None:
        return

    try:
        progress_callback(progress, message, current_step)
    except Exception:
        logger.exception("Progress callback failed")


def extract_sources(research):
    """Extract unique URLs from research text."""

    urls = re.findall(
        r"https?://[^\s<>\"')\]]+",
        research
    )

    return list(dict.fromkeys(urls))


def invoke_with_retry(chain, inputs, max_retries=3):
    """Retry Groq requests when rate limits occur."""

    for attempt in range(max_retries):
        try:
            return chain.invoke(inputs)

        except RateLimitError:
            if attempt == max_retries - 1:
                raise

            wait_time = 5 * (attempt + 1)

            logger.warning(
                "Rate limit reached. Retrying in %s seconds.",
                wait_time
            )

            time.sleep(wait_time)


# --------------------------------------------------
# MAIN RESEARCH PIPELINE
# --------------------------------------------------

def run_research_pipeline(topic, progress_callback=None):

    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("Please provide a valid research topic.")

    topic = topic.strip()

    try:

        # STEP 1: INITIALIZATION

        update_progress(
            progress_callback,
            5,
            "Initializing research pipeline...",
            1
        )

        logger.info("Research started: %s", topic)

        # STEP 2: WEB SEARCH

        update_progress(
            progress_callback,
            15,
            "Searching the web using Tavily...",
            1
        )

        search_results = web_search.invoke({
            "query": topic
        })

        if not search_results or "Web search failed:" in search_results:
            raise RuntimeError(
                f"Web search failed: {search_results}"
            )

        logger.info("Web search completed.")

        update_progress(
            progress_callback,
            35,
            "Web search completed. Extracting URLs...",
            1
        )

        # STEP 3: EXTRACT URLS

        sources = extract_sources(search_results)

        if not sources:
            raise RuntimeError("No URLs found in search results.")

        selected_urls = sources[:2]

        # STEP 4: SCRAPE WEBPAGES

        update_progress(
            progress_callback,
            40,
            "Reading and analyzing webpages...",
            2
        )

        scraped_content = []

        for index, url in enumerate(selected_urls):

            logger.info("Scraping URL: %s", url)

            try:
                content = scrape_url.invoke({
                    "url": url
                })

                if content and not content.startswith(
                    "Could not scrape URL:"
                ):
                    scraped_content.append(
                        f"SOURCE: {url}\n\n{content}"
                    )

            except Exception:
                logger.exception("Failed to scrape: %s", url)

            progress = 40 + int(
                ((index + 1) / len(selected_urls)) * 15
            )

            update_progress(
                progress_callback,
                progress,
                f"Analyzed source {index + 1} of {len(selected_urls)}",
                2
            )

        research_findings = "\n\n".join(scraped_content)

        if not research_findings:
            research_findings = (
                "Full webpage extraction was unavailable. "
                "Use the following search snippets instead:\n\n"
                + search_results
            )

        logger.info("Source analysis completed.")

        # STEP 5: WRITER CHAIN

        update_progress(
            progress_callback,
            65,
            "Generating research report...",
            3
        )

        research_material = (
            f"WEB SEARCH RESULTS:\n\n"
            f"{search_results[:4000]}\n\n"
            f"EXTRACTED RESEARCH:\n\n"
            f"{research_findings[:7000]}"
        )

        report = invoke_with_retry(
            writer_chain,
            {
                "topic": topic,
                "research": research_material
            }
        )

        if not report:
            raise RuntimeError(
                "Writer failed to generate the report."
            )

        logger.info("Research report generated.")

        # STEP 6: CRITIC CHAIN

        update_progress(
            progress_callback,
            80,
            "Evaluating research report quality...",
            4
        )

        critique = invoke_with_retry(
            critic_chain,
            {
                "report": report[:5000]
            }
        )

        if not critique:
            critique = "Critic evaluation unavailable."

        logger.info("Report evaluation completed.")

        # STEP 7: FINAL RESULT

        update_progress(
            progress_callback,
            95,
            "Finalizing research report...",
            4
        )

        result = {
            "topic": topic,
            "report": report,
            "critique": critique,
            "research": research_findings,
            "search_results": search_results,
            "sources": sources,
            "status": "completed"
        }

        update_progress(
            progress_callback,
            100,
            "Research completed successfully!",
            4
        )

        logger.info("Research pipeline completed.")

        return result

    except Exception as error:

        logger.exception(
            "Research pipeline failed: %s",
            topic
        )

        raise RuntimeError(
            f"Research pipeline failed: {str(error)}"
        ) from error
