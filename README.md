# Senegal Cars Data App

Final exam project for the Data Collection course

Author: Joel Bocovo, AIMS Senegal, 2026-2027

Course: Data Collection, taught by Abdoul Wahab Diallo

Deployed application: [senegal-cars-joel-v2.streamlit.app](https://senegal-cars-joel-v2.streamlit.app/)

Evaluation forms: [Kobo](https://ee.kobotoolbox.org/x/v32KGjB7) and [Google Forms](https://docs.google.com/forms/d/e/1FAIpQLScRvbyAKAnf2BPqWXYOwRdBJMYMmgwrb7vdhtQVagwfo19AKg/viewform)

## Overview

In this project, I collected car ads published on two Senegalese websites. The data was cleaned, saved in a SQLite database and presented in a Streamlit application. Users can then give their opinion on the application through a Kobo form or a Google Forms form.

| Source | Website | Pages scraped | Variables |
|---|---|---|---|
| Dakar-Auto | https://dakar-auto.com/senegal/voitures-4 | all pages (1 to 2 780) | brand, model, year, condition, price, mileage, transmission, fuel, owner, image URL, category |
| Gaaraas | https://www.gaaraas.com/fr/users/dakar-auto | 100 pages (ads only appear up to page 13) | brand, model, year, price, mileage, gearbox, region |

## Project content

| Task | Tool | Files |
|---|---|---|
| 1. Scraping and cleaning | Selenium only, on Google Colab | `notebooks/Selenium_Dakar_Auto_scraping_cleaning.ipynb`, `notebooks/Selenium_Gaaraas_scraping_cleaning.ipynb` |
| 2. Scraping without cleaning | Web Scraper (Chrome extension) | `webscraper/sitemap_dakar_auto.json`, `webscraper/sitemap_gaaraas.json`, raw data in `data/raw/*_webscraper_raw.csv` |
| 3. Application | Streamlit | `app.py` |
| 4. Database | SQLite (`sqlite3`) | `data/cars_database.db` |
| Raw Selenium data (used by the before and after page) | Selenium | `data/raw/*_selenium_raw.csv` |
| 5. Evaluation forms | KoboToolbox and Google Forms | `forms/XLSForm_Web_App_Evaluation.xlsx`, `forms/create_google_form.gs` |

## How the application works

The sidebar offers seven options.

1. Scrape data: choose how many pages to scrape, then click on *Dakar-Auto data* or *Gaaraas data*. The application collects the pages with requests and BeautifulSoup, cleans them using the same steps as in the notebooks, and displays the result. The data can be downloaded as a CSV file, and it is also saved in the database (tables `dakar_auto_app` and `gaaraas_app`).
2. Download raw data: gives access to the uncleaned data collected with Web Scraper, for each website.
3. Dashboard: shows key figures and charts built from the clean Selenium data stored in the database (tables `dakar_auto` and `gaaraas`). The results can be filtered by brand and by year.
4. Price estimator: the user describes a car (brand, model, gearbox, year, mileage) and the app looks for similar ads in the database. The estimate is the median price of these ads, shown with the usual price range, a chart and the 5 closest ads. If fewer than 5 similar ads are found, the search is widened step by step.
5. Before and after cleaning: compares the raw Selenium data with the clean table. It lists every problem found (duplicates, year 0, prices like "NC" or 1 FCFA, missing or negative mileages) with the number of ads concerned and what the cleaning did, and shows charts and summary tables before and after.
6. Explore the database: filters (brand, gearbox, fuel, price, year) are turned into a real SQL query, which can be displayed. The results appear as a gallery of ads with their photos or as a table, and can be downloaded. Users can also write their own SELECT query; the database is opened in read-only mode, so the data cannot be changed from the app.
7. Evaluate the App: links to the Kobo form and the Google Forms form.

## Database

The file `data/cars_database.db` contains the following tables.

| Table | Content |
|---|---|
| `dakar_auto` | clean Dakar-Auto data collected with Selenium |
| `gaaraas` | clean Gaaraas data collected with Selenium |
| `dakar_auto_app`, `gaaraas_app` | data scraped from the application (these tables are created the first time scraping is run) |

## Results

| Source | Ads collected with Selenium | After cleaning |
|---|---|---|
| Dakar-Auto | 55 588 (2 780 pages) | 55 585 rows, 12 variables, no missing values |
| Gaaraas | 245 (13 pages with ads out of 100) | 245 rows, 7 variables, no missing values |

With Web Scraper, I obtained 55 588 raw rows for Dakar-Auto (2 780 pages) and 245 raw rows for Gaaraas.

## Data cleaning steps

The notebooks follow these steps:

1. Remove duplicates, based on the ad reference or the ad link.
2. Delete the variables that have more than 80% missing values.
3. Remove extra characters and convert the values. For example, `'5 500 000 F CFA'` becomes `5500000`, `'180000 km'` becomes `180000`, `'NC'` and a year equal to 0 are replaced by NaN, and brand names start with a capital letter.
4. Replace impossible values with NaN: prices below 100 000 FCFA or above 500 000 000 FCFA, and mileage below 0 km or above 1 000 000 km.
5. Fill missing numerical values after looking at their distribution (pairplot and describe). The median is used for skewed variables.
6. Fill missing categorical values with the mode.

## Running the application locally

```bash
pip install -r requirements.txt
streamlit run app.py
```
