# Airbnb Value Score: Finding Overpriced Listings and Hidden Gems in San Diego

Final project for **Topics in Computer Science I (Introduction to Machine Learning)**, University of Sharjah.
Instructor: Dr. Bouziane Brik.

Authors: Fahad Mohammed (U23100370), Andreh Tabbah (U23106469)

## Overview

A high Airbnb price does not show whether a listing is good value. This project predicts what each San Diego listing *should* cost from what it is (size, room type, amenities, location), compares that with the real price, combines the gap with review quality (star rating and VADER sentiment of the review text), and labels every listing as **Overpriced**, **Fair** or **Hidden gem**.

Pipeline in one line: clean data, explore, cluster locations, score review sentiment, predict price, compute the value score and labels, classify the labels.

## Key results

| Part | Result |
|---|---|
| Price model (Random Forest, test split) | MAE 0.242, RMSE 0.335, R² 0.799 on log price (baseline MAE 0.605) |
| Price model (5-fold cross-validation) | MAE 0.271, R² 0.739 |
| Labels (11,263 listings) | 9,481 Fair (84.2%), 1,309 Overpriced (11.6%), 473 Hidden gem (4.2%) |
| Label classifier (tuned Random Forest) | macro F1 0.664, accuracy 0.820 |

Models compared: Linear Regression, Decision Tree and Random Forest for price; Logistic Regression, Decision Tree and Random Forest for the labels. K-Means (k = 8) groups listings by location, and DBSCAN is used as a comparison.

## Data

- Source: [Inside Airbnb](https://insideairbnb.com), San Diego, California, snapshot scraped on 21-23 September 2026.
- `listings.csv`: one row per listing.
- `reviews.csv`: 977,802 guest reviews, of which 875,339 are English and scored with VADER.
- Please credit Inside Airbnb and follow the license terms on its data page.

## Repository structure

```
airbnb-value-score/
├── README.md
├── requirements.txt
├── data/
│   ├── raw/
│   │   ├── listings.csv                 Inside Airbnb listings
│   │   └── reviews.csv                  Inside Airbnb reviews (not in the repo, see below)
│   └── processed/
│       ├── listings_clean.csv           after cleaning (11,304 listings)
│       ├── listings_clustered.csv       + K-Means and DBSCAN clusters
│       ├── review_sentiment.csv         average VADER sentiment per listing
│       └── listings_labeled.csv         final table with value score labels (11,263 listings)
├── notebooks/
│   ├── load_and_clean.ipynb             1. loading and cleaning
│   ├── eda.ipynb                        2. exploratory analysis
│   ├── clustering.ipynb                 3. K-Means and DBSCAN
│   ├── sentiment_analysis.ipynb         4. review cleaning and VADER scoring
│   ├── price_model.ipynb                5. price models, feature importance, saved model
│   └── value_score.ipynb                6. out-of-fold expected price, value score, labels, label classifier
├── models/
│   ├── price_model.pkl                  Random Forest price model (not in the repo, see below)
│   └── feature_columns.pkl              the 30 model columns, in order
├── outputs/
│   ├── model_results.csv                price model comparison
│   ├── classification_results.csv       label classifier comparison
│   └── figures/                         EDA plots, feature importance, confusion matrix
└── report/
    └── report.pdf                       final report
```

## How to run

The notebooks were written for **Google Colab** with the project stored in Google Drive:

```python
base = '/content/drive/MyDrive/airbnb-value-score/data'
project = '/content/drive/MyDrive/airbnb-value-score'
```

1. Put the repository folder in your Google Drive as `airbnb-value-score` (or change `base` and `project` at the top of each notebook to a local path).
2. Place `listings.csv` and `reviews.csv` from Inside Airbnb in `data/raw/`.
3. Run the notebooks in this order: `load_and_clean`, `eda`, `clustering`, `sentiment_analysis`, `price_model`, `value_score`. Each notebook saves the file the next one needs.
4. To run locally, install the requirements first:

```bash
pip install -r requirements.txt
```

The sentiment step is the slowest (about 875,000 reviews).

## Large files

GitHub blocks files above 100 MB, so two files are not committed:

- `data/raw/reviews.csv` (about 300 MB): download it from the Inside Airbnb San Diego data page, or use the file in the course submission.
- `models/price_model.pkl` (about 159 MB): recreate it by running `price_model.ipynb`, or store it with [Git LFS](https://git-lfs.com).

The processed tables are small enough to be included, so `price_model.ipynb` and `value_score.ipynb` can run without the raw reviews.

## Method summary

1. **Cleaning:** removed rows without a price, filtered extreme values, turned the amenities list into a count. Prices are right-skewed (skewness 1.93), so the models predict log price (skewness 0.05).
2. **Clustering:** K-Means on latitude and longitude (k chosen with the silhouette score). DBSCAN (haversine, eps 0.5 km, 10 listings) had a negative silhouette score and is used only as a comparison.
3. **Sentiment:** HTML removed, English reviews kept with a word-list filter, VADER compound score averaged per listing.
4. **Price model:** 12 inputs (30 columns after one-hot encoding), no review columns. Linear Regression, Decision Tree (depth 10) and Random Forest (200 trees) on an 80/20 split, plus a mean baseline.
5. **Value score:** five-fold out-of-fold predictions give every listing an expected price from a model that never saw it. The price gap is `log(price) - log(expected price)`. Shared rooms (41) are excluded because hostel prices are per bed.
6. **Review quality:** only for listings with at least 5 scored reviews and a rating (8,231 listings): the mean of the percentile ranks of the star rating and the sentiment.
7. **Labels:**

| Label | Rule |
|---|---|
| Hidden gem | eligible, gap < -0.2 (about 18% below expected) and quality score >= 0.7 |
| Overpriced | gap > 0.25 (about 28% above expected) and (not eligible or quality score < 0.5) |
| Fair | all other listings |

8. **Label classifier:** 35 inputs (the 30 price-model columns plus price, rating, average sentiment, number of scored reviews and an eligibility flag). The gap, expected price and quality score are excluded to avoid leaking the answer. Macro F1 is the main metric because Fair is 84% of the data.

## Limitations

- One data snapshot, and the price is the listed price, not what guests paid.
- No photos, descriptions or views are used.
- The label thresholds are judgment calls, and the tuned classifier was chosen after looking at the test split, so its scores are slightly optimistic.
- Some extreme Overpriced listings have no reviews and may carry placeholder prices.
- Shared rooms are excluded.

## Future work

Add listing photos and descriptions, use several snapshots to track price changes, and present the labeled listings in an interactive app.
