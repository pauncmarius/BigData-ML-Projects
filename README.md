# 📊 Big Data & Machine Learning Portfolio - Master SIA

This repository contains the practical projects developed for the **Software Tools for Big Data and Machine Learning (ISBD)** course, part of the **Business Information Systems (SIA)** Master's program.

The portfolio covers the entire complex data lifecycle: from real-time ingestion and processing (Streaming) to advanced exploratory data analysis (EDA) and predictive modeling on massive datasets using distributed architectures.

---

## 🛠️ Global Tech Stack

### **Data Engineering & Streaming**
* **Languages:** Python, SQL
* **Platforms:** Apache Kafka (Multi-Broker Cluster in KRaft mode)
* **Infrastructure:** Docker, Docker Compose

### **Distributed Machine Learning (Big Data)**
* **Platform:** Apache Spark (PySpark), Apache Hadoop
* **Environment:** Jupyter Notebooks
* **Storage Formats:** Apache Parquet, JSONL, CSV

### **Advanced Data Science & Analytics**
* **Language:** R
* **Ecosystem:** Tidyverse, Tidymodels
* **Dynamic Reporting:** Quarto / RMarkdown (Interactive HTML)

---

## 🚀 Part 1: Real-Time E-Commerce Pipeline (Apache Kafka)
**Component: Real-Time Data Streaming**

A distributed system simulating the transaction processing of an online store. It uses a Kafka cluster configured with 3 independent brokers to demonstrate fault tolerance, scalability, and message co-location based on partitioning keys.

### 🧩 File Architecture:
* `docker-compose.yml`: Defines and instantiates the Kafka cluster consisting of 3 broker nodes running without ZooKeeper (KRaft).
* **Producers:**
  * `producer_orders.py`: Generates a continuous stream of synthetic orders. It uses `order_id` as the Kafka key to guarantee that all events of the same order land on the same partition.
  * `producer_payments.py`: Extracts known order IDs and asynchronously generates their payment status (`APPROVED`/`DECLINED`).
* **Consumers:**
  * `consumer_enrichment.py`: Subscribes to both topics, performs an in-memory **Stream-to-Stream Join**, and saves the consolidated data in JSONL format (`enriched_orders.jsonl`).
  * `consumer_analytics.py`: Performs minute-level statistical aggregations (total volume in EUR and number of transactions) and writes the data to a rolling CSV file.

---

## 🧠 Part 2: Bank Marketing Classification (Apache Spark & Hadoop)
**Component: Distributed Machine Learning**

Scalable predictive analysis on a banking dataset (over 41,000 records) to predict whether a client will subscribe to a term deposit following direct marketing campaigns. The pipeline is modularized into 4 Jupyter notebooks:

* 📓 **NB1: Spark Setup & Data Loading**
  * Spark session configuration and ingestion optimization by converting raw files into the columnar **Parquet** format.
* 📓 **NB2: Exploratory Data Analysis (EDA)**
  * Calculating distributed descriptive statistics and generating macroeconomic correlations (e.g., the impact of the 3M Euribor rate) using Spark's built-in profilers and visual renderings (Matplotlib/Seaborn).
* 📓 **NB3: Data Cleaning & Feature Engineering**
  * Data manipulation via Spark SQL and assembling a complete transformation pipeline (`StringIndexer`, `OneHotEncoder`, `VectorAssembler`). Reproducible splitting of data into Train/Test subsets (70/30).
* 📓 **NB4: Machine Learning & Spark Optimizations**
  * Comparative evaluation of two ensemble models: **Random Forest** and **Gradient Boosted Trees (GBT)**, using AUC-ROC as the primary metric.
  * Practical demonstration of performance optimization techniques: **Caching/Persistence** and a comparative execution time analysis between `repartition()` and `coalesce()`.

---

## 📈 Part 3: Bank Marketing EDA & Fine-Tuning (Tidyverse & Tidymodels)
**Component: Advanced Analytics & Modern Data Science Frameworks**

A complete statistical modeling and hyperparameter optimization workflow utilizing the native R ecosystem. The project is structured as high-fidelity interactive HTML web reports, compiled via Quarto, offering a granular analysis of predictors.

### 🗂️ HTML Modules Structure:
* 📑 **`00_main.html`**: The main dashboard and synthesis of the project objectives.
* 📑 **`01_non_graphical_eda.html`**: Data quality analysis, missing values identification, and initial table structure determination.
* 📑 **`02_eda_numeric_distributions.html` & `03_eda_categorical.html`**: Study of univariate distributions (age, balance, profession, education) to detect skewness and anomalies.
* 📑 **`04_eda_numeric_vs_target.html` & `05_eda_categorical_vs_target.html`**: Bivariate analysis in relation to the target variable to isolate the behavior of clients who accepted the bank's offer.
* 📑 **`06_eda_correlation.html`**: Extended correlation matrix and isolation of collinear variables within the general economic context.
* 📑 **`07_fine_tuning.html`**: Implementation of advanced cross-validation and Grid Search techniques within the **Tidymodels** framework for the optimal calibration of tree-based models.
