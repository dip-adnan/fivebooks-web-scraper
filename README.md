# Five Books Web Scraper — 2,000+ Book Recommendation Records

## Project Overview

This is an academic web-scraping project developed using Python.

The scraper collects book recommendation data from the publicly accessible **Five Books** website and saves the collected information into a structured CSV dataset.

The project is designed to collect **2,000+ unique records**.

## Data Source

**Website:** Five Books
**URL:** https://fivebooks.com/

The scraper collects recommendation information from different book categories.

## Dataset

The generated dataset contains 4 attributes:

| Column       | Description                     |
| ------------ | ------------------------------- |
| `book_title` | Title of the recommended book   |
| `author`     | Author of the book              |
| `expert`     | Expert who recommended the book |
| `category`   | Category of the recommendation  |

## Technologies Used

* Python 3
* Requests
* BeautifulSoup
* CSV
* Regular Expressions
* Git
* GitHub

## Project Structure

```text
fivebooks-web-scraper/
│
├── scraper.py
├── requirements.txt
├── README.md
├── .gitignore
│
└── data/
    └── fivebooks_dataset.csv
```

## Installation

Make sure Python 3 is installed.

Install the required packages:

```bash
pip install -r requirements.txt
```

## How to Run

Run the scraper from the project root:

```bash
python scraper.py
```

The program collects records from multiple Five Books categories, removes duplicate records, and saves the final dataset as:

```text
data/fivebooks_dataset.csv
```

## Scraping Process

The scraper:

1. Starts from several Five Books categories.
2. Downloads category pages.
3. Extracts recommendation headings.
4. Identifies the recommending expert.
5. Extracts book titles and authors.
6. Detects additional category pages.
7. Removes duplicate records.
8. Continues until the target of 2,000 records is reached.
9. Saves the records into a CSV file.

## Dataset Output

The scraper is configured with a target of:

```text
2,000 records
```

The final output is stored in:

```text
data/fivebooks_dataset.csv
```

The dataset contains four columns:

```text
book_title
author
expert
category
```

## Ethical Web Scraping

This project is intended for academic use.

* Only publicly accessible website data is collected.
* No login or authentication is bypassed.
* No private information is collected.
* A delay is included between requests.
* The scraper does not attempt to bypass access controls.
* Duplicate records are removed before saving the dataset.

## Assignment Purpose

This project demonstrates:

* Web scraping
* HTML parsing
* Data extraction
* Data cleaning
* Duplicate detection
* CSV dataset generation
* Python programming
* Git and GitHub version control

## Result

The scraper successfully collected:

**2,000+ book recommendation records**

and generated the CSV dataset:

```text
data/fivebooks_dataset.csv
```

## Author

**Dip Adnan**
**ID-11230121067**
