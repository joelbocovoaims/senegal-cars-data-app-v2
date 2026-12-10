"""
Final Exam Project - Data Collection (AIMS Senegal)
Streamlit application: scrape car ads, download raw data, dashboard of the clean data,
price estimator, before/after cleaning, database explorer, evaluation forms.
Author: Joel Bocovo
"""
import os
import sqlite3

import matplotlib.pyplot as plt
import pandas as pd
import requests
import seaborn as sns
import streamlit as st
from bs4 import BeautifulSoup as bs

# ------------------------------------------------------------------ settings
DB_PATH = 'data/cars_database.db'
RAW_FILES = {
    'Dakar-Auto': 'data/raw/dakar_auto_webscraper_raw.csv',
    'Gaaraas': 'data/raw/gaaraas_webscraper_raw.csv',
}
SELENIUM_RAW = {
    'Dakar-Auto': 'data/raw/dakar_auto_selenium_raw.csv',
    'Gaaraas': 'data/raw/gaaraas_selenium_raw.csv',
}
URLS = {
    'Dakar-Auto': 'https://dakar-auto.com/senegal/voitures-4?&page={}',
    'Gaaraas': 'https://www.gaaraas.com/fr/users/dakar-auto?page={}',
}
TABLES = {'Dakar-Auto': 'dakar_auto', 'Gaaraas': 'gaaraas'}
KOBO_URL = 'https://ee.kobotoolbox.org/x/v32KGjB7'
GOOGLE_FORM_URL = 'https://docs.google.com/forms/d/e/1FAIpQLScRvbyAKAnf2BPqWXYOwRdBJMYMmgwrb7vdhtQVagwfo19AKg/viewform'
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                         '(KHTML, like Gecko) Chrome/124.0 Safari/537.36'}

st.set_page_config(page_title='Senegal Cars Data App', layout='wide')
st.markdown("""
<style>
h1 {text-align: center;}
div.stButton > button {width: 100%;}
[data-testid="stMetricValue"] {font-size: 1.6rem;}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ scraping (BeautifulSoup)
def scrape_dakar_auto(page):
    """Scrape one page of dakar-auto.com (cars)."""
    soup = bs(requests.get(URLS['Dakar-Auto'].format(page), headers=HEADERS, timeout=30).content, 'html.parser')
    data = []
    for card in soup.find_all('div', class_='listing-card'):
        try:
            header = card.find('h4', class_='listing-card__header__category')
            condition = header.find('small').text.strip()
            category = header.text.replace(condition, '').strip()
            words = card.find('h2', class_='listing-card__header__title').text.split()
            price = card.find('h3', class_='listing-card__header__price').text.strip()
            reference = mileage = transmission = fuel = None
            for li in card.find_all('li', class_='listing-card__attribute'):
                text = li.text.strip()
                if 'Ref.' in text:
                    reference = text.replace('Ref.', '').strip()
                elif 'km' in text:
                    mileage = text
                elif text in ['Automatique', 'Manuelle']:
                    transmission = text
                else:
                    fuel = text
            owner = card.find('p', class_='time-author')
            img = card.find('img')
            data.append({
                'brand': words[0], 'model': ' '.join(words[1:-1]), 'year': words[-1],
                'condition': condition, 'price': price, 'mileage': mileage,
                'transmission': transmission, 'fuel': fuel,
                'owner': owner.text.replace('Par', '', 1).strip() if owner else None,
                'img_link': img['src'] if img else None,
                'category': category, 'reference': reference,
            })
        except Exception:
            pass
    return data


def scrape_gaaraas(page):
    """Scrape one page of gaaraas.com (Dakar-Auto seller)."""
    soup = bs(requests.get(URLS['Gaaraas'].format(page), headers=HEADERS, timeout=30).content, 'html.parser')
    data = []
    for card in soup.find_all('a', class_='common-ad-card'):
        try:
            words = card.find('h4').text.split()
            price = card.find('span', class_='price')
            mileage = card.select_one('div.ad-vehicle-mileage div.value')
            gearbox = card.select_one('div.transmission span')
            data.append({
                'brand': words[1], 'model': ' '.join(words[2:]), 'year': words[0],
                'price': price.text.strip() if price else None,
                'mileage': mileage.text.strip() if mileage else None,
                'gearbox': gearbox.text.strip() if gearbox else None,
                'region': card.find('div', class_='location').text.strip(),
                'link': card.get('href'),
            })
        except Exception:
            pass
    return data


def to_number(column, remove=()):
    """'5 500 000 F CFA' -> 5500000 ; 'NC' -> NaN"""
    column = column.astype(str)
    for text in list(remove) + [' ', '\xa0', ' ']:
        column = column.str.replace(text, '')
    return pd.to_numeric(column, errors='coerce')


def clean(df, source):
    """Same cleaning steps as in the Selenium notebooks."""
    if df.empty:
        return df
    key = 'reference' if source == 'Dakar-Auto' else 'link'
    df = df.drop_duplicates(subset=key)
    df['price'] = to_number(df['price'], ['F CFA'])
    df['mileage'] = to_number(df['mileage'], ['km'])
    df['year'] = pd.to_numeric(df['year'], errors='coerce')
    df.loc[(df['year'] < 1950) | (df['year'] > 2027), 'year'] = None
    df['brand'] = df['brand'].str.strip().str.title()
    for col in ['price', 'mileage', 'year']:
        df[col] = df[col].fillna(df[col].median())
    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]) and df[col].isna().any() and df[col].notna().any():
            df[col] = df[col].fillna(df[col].mode()[0])
    for col in ['price', 'mileage', 'year']:
        if df[col].notna().all():
            df[col] = df[col].astype('int')
    if source == 'Gaaraas':
        df = df.drop(columns='link')
    return df.reset_index(drop=True)


def save_to_database(df, table):
    """Store the scraped data in the SQL database (table <table>_app)."""
    conn = sqlite3.connect(DB_PATH)
    df.to_sql(f'{table}_app', conn, if_exists='append', index=False)
    total = pd.read_sql_query(f'SELECT COUNT(*) AS n FROM {table}_app', conn)['n'][0]
    conn.close()
    return total


@st.cache_data
def read_table(table):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(f'SELECT * FROM {table}', conn)
    conn.close()
    return df


@st.cache_data
def read_raw(path):
    # a big file can be stored compressed (.csv.gz) to stay under the GitHub limit of 25 MB
    if not os.path.exists(path) and os.path.exists(path + '.gz'):
        path = path + '.gz'
    return pd.read_csv(path)


def csv_bytes(df):
    return df.to_csv(index=False).encode('utf-8')


def money(value):
    return f'{value:,.0f} FCFA'.replace(',', ' ')


def kilometers(value):
    return f'{value:,.0f} km'.replace(',', ' ')


def run_query(sql, params=()):
    """Run a query on the database in read-only mode (nobody can change the data from the app)."""
    conn = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)
    try:
        return pd.read_sql_query(sql, conn, params=list(params))
    finally:
        conn.close()


def readable_sql(sql, params):
    """Put the values inside the query so that it can be shown to the user."""
    for value in params:
        value = f"'{value}'" if isinstance(value, str) else str(value)
        sql = sql.replace('?', value, 1)
    return sql


@st.cache_data
def before_cleaning(source):
    """Read the raw Selenium data (before cleaning) and count every problem the cleaning had to fix.
    Returns the raw data with each missing or invalid value set to NaN, and the table of problems."""
    before = pd.read_csv(SELENIUM_RAW[source])
    key = 'reference' if source == 'Dakar-Auto' else 'link'
    duplicates = before[key].duplicated().sum()
    before = before.drop_duplicates(subset=key)
    before['year'] = pd.to_numeric(before['year'], errors='coerce')
    before['price'] = to_number(before['price'], ['F CFA'])
    before['mileage'] = to_number(before['mileage'], ['km'])

    no_year = before['year'].isna()
    bad_year = (before['year'] < 1950) | (before['year'] > 2027)
    no_price = before['price'].isna()
    bad_price = (before['price'] < 100000) | (before['price'] > 500000000)
    no_mileage = before['mileage'].isna()
    bad_mileage = (before['mileage'] < 0) | (before['mileage'] > 1000000)
    no_model = before['model'].isna()
    problems = pd.DataFrame([
        ['Duplicated ads (same ad collected twice)', duplicates, 'Removed'],
        ['Year missing or not a number', no_year.sum(), 'Replaced by the median year'],
        ['Impossible year (0, before 1950 or after 2027)', bad_year.sum(), 'Replaced by the median year'],
        ['Price missing or not a number (for example "NC")', no_price.sum(), 'Replaced by the median price'],
        ['Impossible price (under 100 000 or over 500 million FCFA)', bad_price.sum(), 'Replaced by the median price'],
        ['Mileage missing', no_mileage.sum(), 'Replaced by the median mileage'],
        ['Impossible mileage (negative or over 1 million km)', bad_mileage.sum(), 'Replaced by the median mileage'],
        ['Model missing', no_model.sum(), 'Replaced by the most frequent model'],
    ], columns=['Problem found in the raw data', 'Number of ads', 'What the cleaning did'])
    problems = problems[problems['Number of ads'] > 0].reset_index(drop=True)

    numbers = before[['price', 'mileage', 'year']].copy()  # raw numbers, impossible values included
    # every invalid value counts as missing in the "before" picture
    before.loc[bad_year, 'year'] = None
    before.loc[bad_price, 'price'] = None
    before.loc[bad_mileage, 'mileage'] = None
    if source == 'Gaaraas':
        before = before.drop(columns='link')
    return before.reset_index(drop=True), problems, numbers.reset_index(drop=True)


# ------------------------------------------------------------------ sidebar
st.sidebar.markdown('## User Input Features')
pages = st.sidebar.selectbox('Number of pages to scrape', list(range(1, 101)), index=1)
option = st.sidebar.selectbox('Options', ['Scrape data (BeautifulSoup)',
                                          'Download raw data (Web Scraper)',
                                          'Dashboard of the clean data (Selenium)',
                                          'Price estimator',
                                          'Before and after cleaning',
                                          'Explore the database (SQL)',
                                          'Evaluate the App'])
st.sidebar.markdown('---')
st.sidebar.caption('Final exam project, Data Collection course  \nAIMS Senegal, 2026-2027  \nJoel Bocovo')

# ------------------------------------------------------------------ header
st.title('SENEGAL CARS DATA APP')
st.markdown("""
Welcome! This app gathers car ads posted on two Senegalese websites,
[Dakar-Auto](https://dakar-auto.com/senegal/voitures-4) and [Gaaraas](https://www.gaaraas.com/fr/users/dakar-auto).
Use the menu on the left to scrape fresh ads, download the raw data I collected with Web Scraper,
explore the cleaned data in a dashboard, estimate the price of a car, see what the cleaning changed,
search the database, or tell me what you think of the app.

Built with Python: streamlit, pandas, requests, BeautifulSoup, sqlite3, matplotlib and seaborn.
""")

# ------------------------------------------------------------------ 1. scrape
if option == 'Scrape data (BeautifulSoup)':
    st.subheader(f'Scrape the ads from {pages} page(s)')
    col1, col2 = st.columns(2)
    source = None
    if col1.button('Dakar-Auto data'):
        source = 'Dakar-Auto'
    if col2.button('Gaaraas data'):
        source = 'Gaaraas'
    if source:
        scraper = scrape_dakar_auto if source == 'Dakar-Auto' else scrape_gaaraas
        bar = st.progress(0, text='Starting...')
        rows = []
        for page in range(1, pages + 1):
            try:
                rows += scraper(page)
            except Exception as error:
                st.warning(f'Page {page}: {error}')
            bar.progress(page / pages, text=f'Page {page} of {pages}, {len(rows)} ads so far')
        bar.empty()
        df = clean(pd.DataFrame(rows), source)
        if df.empty:
            st.error('No ads were found on these pages. Please try again in a moment.')
        else:
            st.markdown('#### Data dimension')
            st.write(f'Data dimension: **{df.shape[0]} rows** and **{df.shape[1]} columns**.')
            st.dataframe(df, width='stretch')
            st.download_button('Download data as CSV', csv_bytes(df),
                               file_name=f'{TABLES[source]}_scraped.csv', mime='text/csv')
            total = save_to_database(df, TABLES[source])
            st.success(f'The data was saved in the database (table `{TABLES[source]}_app`, {total} rows in total).')

# ------------------------------------------------------------------ 2. download raw data
elif option == 'Download raw data (Web Scraper)':
    st.subheader('Raw data collected with Web Scraper (before cleaning)')
    col1, col2 = st.columns(2)
    for col, source in zip([col1, col2], ['Dakar-Auto', 'Gaaraas']):
        if col.button(f'{source} raw data'):
            st.session_state['raw'] = source
    source = st.session_state.get('raw')
    path = RAW_FILES.get(source, '')
    if source and not (os.path.exists(path) or os.path.exists(path + '.gz')):
        st.info(f'The raw data for {source} is not available yet.')
    elif source:
        df = read_raw(RAW_FILES[source])
        st.markdown(f'#### {source} raw data')
        st.write(f'Data dimension: **{df.shape[0]} rows** and **{df.shape[1]} columns**.')
        st.dataframe(df.head(1000), width='stretch')
        st.caption('Only the first 1 000 rows are shown here, but the CSV file contains all of them.')
        st.download_button('Download data as CSV', csv_bytes(df),
                           file_name=RAW_FILES[source].split('/')[-1], mime='text/csv')

# ------------------------------------------------------------------ 3. dashboard
elif option == 'Dashboard of the clean data (Selenium)':
    source = st.radio('Data source', ['Dakar-Auto', 'Gaaraas'], horizontal=True)
    df = read_table(TABLES[source])
    st.caption(f'These figures come from the data I collected and cleaned with Selenium, stored in the database (table `{TABLES[source]}`).')

    with st.expander('Filters', expanded=False):
        brands = st.multiselect('Brands', sorted(df['brand'].unique()))
        years = st.slider('Year', int(df['year'].min()), int(df['year'].max()),
                          (int(df['year'].min()), int(df['year'].max())))
    if brands:
        df = df[df['brand'].isin(brands)]
    df = df[(df['year'] >= years[0]) & (df['year'] <= years[1])]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric('Number of cars', f'{len(df):,}'.replace(',', ' '))
    k2.metric('Median price', f"{df['price'].median():,.0f} FCFA".replace(',', ' '))
    k3.metric('Median mileage', f"{df['mileage'].median():,.0f} km".replace(',', ' '))
    k4.metric('Median year', f"{df['year'].median():.0f}")

    sns.set_theme(style='whitegrid')
    c1, c2 = st.columns(2)
    with c1:
        fig, ax = plt.subplots(figsize=(6, 4))
        top = df['brand'].value_counts().head(10)
        sns.barplot(x=top.values, y=top.index, ax=ax, color='#2a9d8f')
        ax.set_title('Top 10 brands (number of ads)')
        ax.set_xlabel('Number of ads'); ax.set_ylabel('')
        st.pyplot(fig)
    with c2:
        fig, ax = plt.subplots(figsize=(6, 4))
        top_brands = df['brand'].value_counts().head(10).index
        med = df[df['brand'].isin(top_brands)].groupby('brand')['price'].median().sort_values() / 1e6
        sns.barplot(x=med.values, y=med.index, ax=ax, color='#e9c46a')
        ax.set_title('Median price of the top 10 brands')
        ax.set_xlabel('Median price (million FCFA)'); ax.set_ylabel('')
        st.pyplot(fig)

    c3, c4 = st.columns(2)
    with c3:
        fig, ax = plt.subplots(figsize=(6, 4))
        by_year = df[df['year'] >= 1995].groupby('year')['price'].median() / 1e6
        ax.plot(by_year.index, by_year.values, marker='o', color='#264653')
        ax.set_title('Median price by year of the car')
        ax.set_xlabel('Year'); ax.set_ylabel('Median price (million FCFA)')
        st.pyplot(fig)
    with c4:
        fig, ax = plt.subplots(figsize=(6, 4))
        limit = df['price'].quantile(0.99)
        sns.histplot(df[df['price'] <= limit]['price'] / 1e6, bins=40, ax=ax, color='#f4a261')
        ax.set_title('Price distribution (99% of the ads)')
        ax.set_xlabel('Price (million FCFA)'); ax.set_ylabel('Number of ads')
        st.pyplot(fig)

    gear = 'transmission' if source == 'Dakar-Auto' else 'gearbox'
    third = 'category' if source == 'Dakar-Auto' else 'region'
    c5, c6 = st.columns(2)
    with c5:
        fig, ax = plt.subplots(figsize=(6, 4))
        counts = df[gear].value_counts()
        ax.pie(counts.values, labels=counts.index, autopct='%1.0f%%', colors=sns.color_palette('Set2'))
        ax.set_title(f'Share of each {gear} type')
        st.pyplot(fig)
    with c6:
        fig, ax = plt.subplots(figsize=(6, 4))
        counts = df[third].value_counts().head(8)
        sns.barplot(x=counts.values, y=counts.index, ax=ax, color='#8ab17d')
        ax.set_title(f'Number of ads by {third}')
        ax.set_xlabel('Number of ads'); ax.set_ylabel('')
        st.pyplot(fig)

    if source == 'Dakar-Auto':
        c7, c8 = st.columns(2)
        with c7:
            fig, ax = plt.subplots(figsize=(6, 4))
            counts = df['fuel'].value_counts().head(6)
            sns.barplot(x=counts.values, y=counts.index, ax=ax, color='#457b9d')
            ax.set_title('Number of ads by fuel type'); ax.set_xlabel('Number of ads'); ax.set_ylabel('')
            st.pyplot(fig)
        with c8:
            fig, ax = plt.subplots(figsize=(6, 4))
            med = df.groupby('condition')['price'].median() / 1e6
            sns.barplot(x=med.index, y=med.values, ax=ax, color='#e76f51')
            ax.set_title('Median price, used vs new'); ax.set_ylabel('Median price (million FCFA)'); ax.set_xlabel('')
            st.pyplot(fig)

    st.markdown('#### Clean data')
    st.dataframe(df.head(1000), width='stretch',
                 column_config={'year': st.column_config.NumberColumn(format='%d')})
    st.download_button('Download the clean data as CSV', csv_bytes(df),
                       file_name=f'{TABLES[source]}_clean.csv', mime='text/csv')

# ------------------------------------------------------------------ 4. price estimator
elif option == 'Price estimator':
    st.subheader('How much is this car worth?')
    st.write('Describe a car and the app looks for similar ads in the database. '
             'The estimate is the median price of those ads, so a few very cheap or very expensive ads do not change it much.')
    source = st.radio('Compare with the ads of', ['Dakar-Auto', 'Gaaraas'], horizontal=True)
    df = read_table(TABLES[source])
    gear = 'transmission' if source == 'Dakar-Auto' else 'gearbox'

    brands = df['brand'].value_counts().index.tolist()
    c1, c2, c3 = st.columns(3)
    brand = c1.selectbox('Brand (most frequent first)', brands)
    models = df[df['brand'] == brand]['model'].value_counts().index.tolist()
    model = c2.selectbox('Model', ['Any model'] + models)
    gearbox = c3.selectbox('Gearbox', ['Any'] + sorted(df[gear].unique()))
    c4, c5 = st.columns(2)
    year = c4.number_input('Year', min_value=1950, max_value=2027, value=2015, step=1)
    mileage = c5.number_input('Mileage (km)', min_value=0, max_value=1000000, value=100000, step=5000)

    cars = df[df['brand'] == brand]
    if gearbox != 'Any':
        cars = cars[cars[gear] == gearbox]
    same_model = cars if model == 'Any model' else cars[cars['model'] == model]
    # start with a strict search, then widen it until at least 5 similar ads are found
    searches = [
        ('same model, year within 2 years, mileage within 30 000 km', same_model, 2, 30000),
        ('same model, year within 4 years, mileage within 60 000 km', same_model, 4, 60000),
        ('same model, year within 4 years, any mileage', same_model, 4, None),
        ('same brand, year within 3 years, any mileage', cars, 3, None),
        ('same brand, any year and mileage', cars, None, None),
    ]
    for label, pool, year_gap, km_gap in searches:
        similar = pool
        if year_gap is not None:
            similar = similar[(similar['year'] - year).abs() <= year_gap]
        if km_gap is not None:
            similar = similar[(similar['mileage'] - mileage).abs() <= km_gap]
        if len(similar) >= 5:
            break

    if similar.empty:
        st.warning('No similar ad was found. Try another gearbox or model.')
    else:
        k1, k2, k3 = st.columns(3)
        k1.metric('Estimated price', money(similar['price'].median()))
        k2.metric('Usual range (half of the ads)',
                  f"{similar['price'].quantile(0.25) / 1e6:.1f} to {similar['price'].quantile(0.75) / 1e6:.1f} M FCFA")
        k3.metric('Similar ads compared', len(similar))
        st.caption(f'Similar ads used: {label}.')

        c6, c7 = st.columns([3, 2])
        with c6:
            fig, ax = plt.subplots(figsize=(7, 4))
            ax.scatter(same_model['year'], same_model['price'] / 1e6, color='#cccccc', s=12, label='Other ads of this car')
            ax.scatter(similar['year'], similar['price'] / 1e6, color='#2a9d8f', s=18, label='Similar ads')
            ax.scatter([year], [similar['price'].median() / 1e6], color='#e63946', marker='*', s=300, label='Your car (estimate)')
            top = max(same_model['price'].quantile(0.99), similar['price'].max()) / 1e6
            ax.set_ylim(0, top * 1.1)
            ax.set_title(f'{brand if model == "Any model" else brand + " " + model}: price by year')
            ax.set_xlabel('Year'); ax.set_ylabel('Price (million FCFA)')
            ax.legend(loc='upper left')
            st.pyplot(fig)
        with c7:
            st.markdown('##### The 5 closest ads')
            # distance: 1 year of difference counts like 25 000 km of difference
            distance = (similar['year'] - year).abs() + (similar['mileage'] - mileage).abs() / 25000
            closest = similar.loc[distance.sort_values().index[:5], ['model', 'year', 'mileage', 'price']].copy()
            closest['mileage'] = closest['mileage'].apply(kilometers)
            closest['price'] = closest['price'].apply(money)
            st.dataframe(closest, hide_index=True, width='stretch',
                         column_config={'year': st.column_config.NumberColumn(format='%d')})
        st.info('This is a simple estimate based on the asking prices of the ads, not an official valuation. '
                'Some mileages and years were missing and were filled with the median during the cleaning, '
                'so take the result as an order of magnitude.')

# ------------------------------------------------------------------ 5. before and after cleaning
elif option == 'Before and after cleaning':
    st.subheader('What the cleaning changed')
    source = st.radio('Data source', ['Dakar-Auto', 'Gaaraas'], horizontal=True)
    before, problems, numbers = before_cleaning(source)
    after = read_table(TABLES[source])
    raw_rows = len(pd.read_csv(SELENIUM_RAW[source], usecols=[0]))
    st.caption('Left: the raw data scraped with Selenium, as it came from the website. '
               f'Right: the same data after the cleaning steps of the notebook (table `{TABLES[source]}` of the database).')

    k1, k2, k3, k4 = st.columns(4)
    k1.metric('Rows before', f'{raw_rows:,}'.replace(',', ' '))
    k2.metric('Rows after', f'{len(after):,}'.replace(',', ' '), delta=f'{len(after) - raw_rows} duplicates', delta_color='off')
    k3.metric('Missing or invalid values before', f'{int(before.isna().sum().sum()):,}'.replace(',', ' '))
    k4.metric('Missing values after', f'{int(after.isna().sum().sum())}')

    st.markdown('#### Problems found and how they were fixed')
    st.dataframe(problems, hide_index=True, width='stretch')

    c1, c2 = st.columns(2)
    with c1:
        fig, ax = plt.subplots(figsize=(6, 4))
        share = pd.DataFrame({'Before cleaning': before.isna().mean() * 100,
                              'After cleaning': after[before.columns].isna().mean() * 100})
        share = share[share['Before cleaning'] > 0].sort_values('Before cleaning')
        share.plot.barh(ax=ax, color=['#e76f51', '#2a9d8f'])
        ax.set_title('Missing or invalid values per variable (%)')
        ax.set_xlabel('% of the ads'); ax.set_ylabel('')
        st.pyplot(fig)
    with c2:
        fig, ax = plt.subplots(figsize=(6, 4))
        prices = pd.DataFrame({'Before cleaning': numbers['price'], 'After cleaning': after['price']})
        prices = prices.melt(var_name='data', value_name='price').dropna()
        prices = prices[prices['price'] > 0]
        sns.boxplot(data=prices, x='data', y='price', hue='data', palette=['#e76f51', '#2a9d8f'], ax=ax, legend=False)
        ax.set_yscale('log')
        ax.set_title('Prices before and after cleaning (log scale)')
        ax.set_xlabel(''); ax.set_ylabel('Price (FCFA)')
        st.pyplot(fig)

    st.markdown('#### Main numbers, before and after')
    c3, c4 = st.columns(2)
    c3.markdown('**Before cleaning** (impossible values still inside)')
    c3.dataframe(numbers.describe().round(0), width='stretch')
    c4.markdown('**After cleaning**')
    c4.dataframe(after[['price', 'mileage', 'year']].describe().round(0), width='stretch')

    if source == 'Dakar-Auto':
        st.markdown('#### A few ads that had a problem')
        raw = pd.read_csv(SELENIUM_RAW[source], dtype={'reference': str})
        wrong = raw[raw['mileage'].isna() | pd.to_numeric(raw['year'], errors='coerce').eq(0)]
        sample = wrong.drop_duplicates('reference').head(5)['reference'].tolist()
        cols = ['reference', 'brand', 'model', 'year', 'price', 'mileage']
        c5, c6 = st.columns(2)
        c5.markdown('**Raw**')
        c5.dataframe(raw[raw['reference'].isin(sample)][cols], hide_index=True, width='stretch')
        c6.markdown('**Clean**')
        c6.dataframe(after[after['reference'].astype(str).isin(sample)][cols], hide_index=True, width='stretch',
                     column_config={'year': st.column_config.NumberColumn(format='%d')})

# ------------------------------------------------------------------ 6. explore the database
elif option == 'Explore the database (SQL)':
    st.subheader('Search the database')
    source = st.radio('Data source', ['Dakar-Auto', 'Gaaraas'], horizontal=True)
    table = TABLES[source]
    gear = 'transmission' if source == 'Dakar-Auto' else 'gearbox'
    df = read_table(table)
    st.caption(f'Every search below is a real SQL query sent to the table `{table}` of the SQLite database.')

    c1, c2, c3 = st.columns(3)
    brands = c1.multiselect('Brands', df['brand'].value_counts().index.tolist())
    gearboxes = c2.multiselect('Gearbox', sorted(df[gear].unique()))
    order = c3.selectbox('Sort by', ['Newest first', 'Cheapest first', 'Most expensive first', 'Lowest mileage first'])
    c4, c5 = st.columns(2)
    max_price = float(df['price'].max() / 1e6)
    price_range = c4.slider('Price (million FCFA)', 0.0, round(max_price + 0.5), (0.0, round(max_price + 0.5)), step=0.5)
    year_range = c5.slider('Year', int(df['year'].min()), int(df['year'].max()), (int(df['year'].min()), int(df['year'].max())))
    fuels, with_photo = [], False
    if source == 'Dakar-Auto':
        c6, c7 = st.columns(2)
        fuels = c6.multiselect('Fuel', df['fuel'].value_counts().index.tolist())
        with_photo = c7.checkbox('Only ads with a real photo', value=True)

    conditions = ['price BETWEEN ? AND ?', 'year BETWEEN ? AND ?']
    params = [int(price_range[0] * 1e6), int(price_range[1] * 1e6), year_range[0], year_range[1]]
    for column, values in [('brand', brands), (gear, gearboxes), ('fuel', fuels)]:
        if values:
            conditions.append(f"{column} IN ({', '.join('?' * len(values))})")
            params += values
    if with_photo:
        conditions.append("img_link NOT LIKE '%empty_car_logo%'")
    sort = {'Cheapest first': 'price ASC', 'Most expensive first': 'price DESC',
            'Newest first': 'year DESC', 'Lowest mileage first': 'mileage ASC'}[order]
    sql = f'SELECT * FROM {table}\nWHERE ' + '\n  AND '.join(conditions) + f'\nORDER BY {sort}'
    result = run_query(sql, params)

    with st.expander('See the SQL query', expanded=False):
        st.code(readable_sql(sql, params), language='sql')
    st.write(f'**{len(result):,} ads** match your search.'.replace(',', ' '))

    if not result.empty:
        view = 'Table'
        if source == 'Dakar-Auto':
            view = st.radio('View', ['Gallery', 'Table'], horizontal=True)
        if view == 'Gallery':
            per_page = 12
            last_page = (len(result) - 1) // per_page + 1
            page = st.number_input(f'Page (1 to {last_page})', min_value=1, max_value=last_page, value=1)
            cards = result.iloc[(page - 1) * per_page: page * per_page]
            for start in range(0, len(cards), 4):
                for col, (_, car) in zip(st.columns(4), cards.iloc[start:start + 4].iterrows()):
                    with col.container(border=True):
                        st.image(car['img_link'], width='stretch')
                        st.markdown(f"**{car['brand']} {car['model']} {car['year']}**  \n"
                                    f"{money(car['price'])}  \n"
                                    f"{kilometers(car['mileage'])}, {car['transmission']}, {car['fuel']}  \n"
                                    f"Sold by {car['owner']}")
        else:
            st.dataframe(result.head(1000), hide_index=True, width='stretch',
                         column_config={'year': st.column_config.NumberColumn(format='%d')})
            if len(result) > 1000:
                st.caption('Only the first 1 000 rows are shown here, but the CSV file contains all of them.')
        st.download_button('Download the result as CSV', csv_bytes(result), file_name=f'{table}_search.csv', mime='text/csv')

    with st.expander('Write your own SQL query (read only)'):
        st.write(f'The tables are `dakar_auto` and `gaaraas`. Only SELECT queries are allowed, and the database is opened in read-only mode.')
        query = st.text_area('SQL query', height=150, value=(
            'SELECT brand, COUNT(*) AS ads, ROUND(AVG(price)) AS average_price\n'
            f'FROM {table}\nGROUP BY brand\nORDER BY ads DESC\nLIMIT 10'))
        if st.button('Run the query'):
            if not query.strip().lower().startswith(('select', 'with')):
                st.error('Only SELECT queries are allowed here.')
            else:
                try:
                    answer = run_query(query)
                    st.write(f'{len(answer)} rows returned.')
                    st.dataframe(answer, hide_index=True, width='stretch')
                except Exception as error:
                    st.error(f'The query did not work: {error}')

# ------------------------------------------------------------------ 7. evaluation
else:
    st.subheader('Tell me what you think')
    st.write('Your feedback will help me improve the app. The form is available on Kobo and on Google Forms, so pick whichever you prefer.')
    col1, col2 = st.columns(2)
    col1.link_button('Kobo Evaluation Form', KOBO_URL, width='stretch')
    col2.link_button('Google Forms Evaluation', GOOGLE_FORM_URL, width='stretch')
