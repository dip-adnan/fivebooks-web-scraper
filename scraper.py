import csv
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


# ============================================================
# SETTINGS
# ============================================================

BASE_URL = "https://fivebooks.com/"

START_CATEGORIES = [
    "https://fivebooks.com/category/fiction/",
    "https://fivebooks.com/category/nonfiction-books/",
    "https://fivebooks.com/category/biography/",
    "https://fivebooks.com/category/philosophy/",
    "https://fivebooks.com/category/mathematics-and-science/",
    "https://fivebooks.com/category/technology/",
    "https://fivebooks.com/category/world/",
]

TARGET_ROWS = 2000

REQUEST_DELAY = 1.0
TIMEOUT = 30

OUTPUT_FILE = Path(
    "data/fivebooks_dataset.csv"
)


# ============================================================
# EXACTLY 4 CSV COLUMNS
# ============================================================

FIELDS = [
    "book_title",
    "author",
    "expert",
    "category"
]


# ============================================================
# HTTP SESSION
# ============================================================

session = requests.Session()

session.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 "
        "(KHTML, like Gecko) "
        "Chrome/151.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9"
})


# ============================================================
# DOWNLOAD PAGE
# ============================================================

def get_soup(url):

    response = session.get(
        url,
        timeout=TIMEOUT
    )

    response.raise_for_status()

    return BeautifulSoup(
        response.text,
        "html.parser"
    )


# ============================================================
# CLEAN TEXT
# ============================================================

def clean_text(text):

    if not text:
        return ""

    text = text.replace(
        "\n",
        " "
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ============================================================
# GET CATEGORY NAME
# ============================================================

def get_category(url):

    path = urlparse(url).path.strip("/")

    parts = path.split("/")

    if "category" in parts:

        index = parts.index(
            "category"
        )

        if index + 1 < len(parts):

            category = parts[index + 1]

            return category.replace(
                "-",
                " "
            ).title()

    return "Unknown"


# ============================================================
# EXTRACT EXPERT
# ============================================================

def extract_expert(list_title):

    list_title = clean_text(
        list_title
    )

    patterns = [
        r"recommended by\s+(.+)$",
        r"selected by\s+(.+)$",
        r"chosen by\s+(.+)$",
        r"curated by\s+(.+)$"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            list_title,
            flags=re.IGNORECASE
        )

        if match:

            return clean_text(
                match.group(1)
            )

    return ""


# ============================================================
# EXTRACT BOOK + AUTHOR
# ============================================================

def extract_book_author(text):

    text = clean_text(
        text
    )

    # Remove numbering such as:
    # 1 The Great Gatsby by F. Scott Fitzgerald

    text = re.sub(
        r"^\d+\s+",
        "",
        text
    )

    # Most Five Books entries use:
    #
    # Book Title by Author

    match = re.search(
        r"\s+by\s+(.+)$",
        text,
        flags=re.IGNORECASE
    )

    if match:

        author = clean_text(
            match.group(1)
        )

        title = clean_text(
            text[:match.start()]
        )

        return title, author

    return text, ""


# ============================================================
# CHECK WHETHER LINK IS A BOOK RECOMMENDATION
# ============================================================

def is_book_link(link):

    text = clean_text(
        link.get_text(
            " ",
            strip=True
        )
    )

    if not text:
        return False

    lower = text.lower()

    # Ignore navigation
    ignored = {
        "read",
        "read more",
        "more",
        "about",
        "contact",
        "support us",
        "privacy policy",
        "terms of service",
        "newsletter"
    }

    if lower in ignored:
        return False

    href = link.get(
        "href",
        ""
    )

    if not href:
        return False

    # Ignore external websites
    if "fivebooks.com" not in href:

        if href.startswith("/"):
            return True

        return False

    # A recommendation normally has:
    #
    # "1 Book Title by Author"
    #
    # or:
    #
    # "Book Title by Author"

    if re.match(
        r"^\d+\s+",
        text
    ):
        return True

    if re.search(
        r"\s+by\s+",
        text,
        flags=re.IGNORECASE
    ):
        return True

    return False


# ============================================================
# SCRAPE ONE CATEGORY PAGE
# ============================================================

def scrape_page(
    url
):

    print(
        f"\nFetching:\n{url}"
    )

    soup = get_soup(
        url
    )

    category = get_category(
        url
    )

    records = []

    # --------------------------------------------------------
    # Find recommendation headings
    # --------------------------------------------------------

    headings = soup.find_all(
        "h3"
    )

    print(
        f"Headings found: {len(headings)}"
    )

    for heading in headings:

        heading_text = clean_text(
            heading.get_text(
                " ",
                strip=True
            )
        )

        # Only recommendation lists
        # containing an expert
        expert = extract_expert(
            heading_text
        )

        if not expert:

            continue

        # ----------------------------------------------------
        # Collect links AFTER this heading
        # until the next H3.
        #
        # This matches the current Five Books structure.
        # ----------------------------------------------------

        element = heading.find_next()

        collected_books = set()

        while element:

            # Stop at next recommendation heading
            if (
                element != heading
                and element.name == "h3"
            ):
                break

            if element.name == "a":

                if is_book_link(
                    element
                ):

                    text = clean_text(
                        element.get_text(
                            " ",
                            strip=True
                        )
                    )

                    book_title, author = (
                        extract_book_author(
                            text
                        )
                    )

                    # Avoid duplicate links
                    if text not in collected_books:

                        collected_books.add(
                            text
                        )

                        if len(book_title) > 1:

                            records.append(
                                {
                                    "book_title":
                                        book_title,

                                    "author":
                                        author,

                                    "expert":
                                        expert,

                                    "category":
                                        category
                                }
                            )

            element = element.find_next()

    return records, soup


# ============================================================
# FIND NEXT PAGE
# ============================================================

def find_next_page(
    soup,
    current_url
):

    # --------------------------------------------------------
    # Look for "Page X →"
    # --------------------------------------------------------

    for link in soup.find_all(
        "a"
    ):

        text = clean_text(
            link.get_text(
                " ",
                strip=True
            )
        )

        if re.match(
            r"Page\s+\d+",
            text,
            flags=re.IGNORECASE
        ):

            href = link.get(
                "href"
            )

            if href:

                next_url = urljoin(
                    current_url,
                    href
                )

                # Make sure it is Five Books
                if "fivebooks.com" in next_url:

                    return next_url

    # --------------------------------------------------------
    # rel="next"
    # --------------------------------------------------------

    next_link = soup.find(
        "a",
        rel=lambda value:
        value and "next" in value
    )

    if next_link:

        href = next_link.get(
            "href"
        )

        if href:

            return urljoin(
                current_url,
                href
            )

    return None


# ============================================================
# DISCOVER CATEGORY LINKS
# ============================================================

def discover_categories(
    soup
):

    categories = set()

    for link in soup.find_all(
        "a",
        href=True
    ):

        href = link.get(
            "href"
        )

        full_url = urljoin(
            BASE_URL,
            href
        )

        # Only Five Books
        if "fivebooks.com/category/" not in full_url:
            continue

        # Remove query parameters
        full_url = full_url.split(
            "?"
        )[0]

        # Remove page URLs
        if "/page/" in full_url:
            continue

        categories.add(
            full_url
        )

    return categories


# ============================================================
# SAVE CSV
# ============================================================

def save_csv(
    records
):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS
        )

        writer.writeheader()

        writer.writerows(
            records
        )


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("FIVE BOOKS WEB SCRAPER")
    print("=" * 70)

    print(
        f"Target records: {TARGET_ROWS}"
    )

    print(
        "CSV columns: 4"
    )

    print(
        "Columns:",
        ", ".join(FIELDS)
    )

    print("=" * 70)

    all_records = []

    # --------------------------------------------------------
    # Prevent duplicate rows
    # --------------------------------------------------------

    seen = set()

    # --------------------------------------------------------
    # Pages already visited
    # --------------------------------------------------------

    visited_pages = set()

    # --------------------------------------------------------
    # Categories to crawl
    # --------------------------------------------------------

    category_queue = list(
        START_CATEGORIES
    )

    category_index = 0

    # --------------------------------------------------------
    # Main crawling loop
    # --------------------------------------------------------

    while (
        category_index
        < len(category_queue)
    ):

        if len(all_records) >= TARGET_ROWS:

            break

        category_url = (
            category_queue[
                category_index
            ]
        )

        category_index += 1

        current_url = category_url

        print("\n")
        print("=" * 70)

        print(
            f"CATEGORY {category_index}:"
        )

        print(
            category_url
        )

        print("=" * 70)

        while current_url:

            if len(all_records) >= TARGET_ROWS:
                break

            if current_url in visited_pages:
                break

            visited_pages.add(
                current_url
            )

            try:

                records, soup = scrape_page(
                    current_url
                )

            except requests.RequestException as error:

                print(
                    "\nRequest failed:"
                )

                print(
                    error
                )

                print(
                    "Waiting 10 seconds..."
                )

                time.sleep(
                    10
                )

                continue

            print(
                f"Records found on page: "
                f"{len(records)}"
            )

            added = 0

            for record in records:

                # Unique recommendation record
                key = (
                    record[
                        "book_title"
                    ].lower(),

                    record[
                        "author"
                    ].lower(),

                    record[
                        "expert"
                    ].lower(),

                    record[
                        "category"
                    ].lower()
                )

                if key in seen:
                    continue

                seen.add(
                    key
                )

                all_records.append(
                    record
                )

                added += 1

                if (
                    len(all_records)
                    >= TARGET_ROWS
                ):
                    break

            print(
                f"New records added: {added}"
            )

            print(
                f"TOTAL RECORDS: "
                f"{len(all_records)}"
            )

            # ------------------------------------------------
            # Find next page
            # ------------------------------------------------

            next_url = find_next_page(
                soup,
                current_url
            )

            if next_url:

                current_url = next_url

                print(
                    "Next page:"
                )

                print(
                    current_url
                )

                time.sleep(
                    REQUEST_DELAY
                )

            else:

                current_url = None

        # ----------------------------------------------------
        # Discover additional categories
        # ----------------------------------------------------

        try:

            category_soup = get_soup(
                category_url
            )

            new_categories = (
                discover_categories(
                    category_soup
                )
            )

            for new_category in new_categories:

                if new_category not in category_queue:

                    category_queue.append(
                        new_category
                    )

        except requests.RequestException:

            pass

    # ========================================================
    # SAVE DATASET
    # ========================================================

    save_csv(
        all_records
    )

    # ========================================================
    # FINAL RESULT
    # ========================================================

    print("\n")
    print("=" * 70)
    print("SCRAPING FINISHED")
    print("=" * 70)

    print(
        f"Pages visited : "
        f"{len(visited_pages)}"
    )

    print(
        f"Total rows    : "
        f"{len(all_records)}"
    )

    print(
        f"CSV file      : "
        f"{OUTPUT_FILE}"
    )

    print("=" * 70)

    if len(all_records) >= TARGET_ROWS:

        print(
            "SUCCESS!"
        )

        print(
            "2000+ primary records collected."
        )

    else:

        print(
            "WARNING!"
        )

        print(
            f"Only {len(all_records)} "
            f"records were collected."
        )

        print(
            "The scraper did not fabricate "
            "or duplicate records."
        )

    print("=" * 70)


# ============================================================
# START
# ============================================================

if __name__ == "__main__":

    main()