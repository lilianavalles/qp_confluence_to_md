# Data Quality Guidance

This guide is a practical starter on how to approach data quality in our projects. It is not exhaustive and the nature of each project will call for a different focus.

As Data Scientists, Analysts or decision makers, data quality should sit at the core of everything we do with data models, insights and tools. We know that decisions are only as strong as the data they’re built on and so are the models.

The two tables below provide complementary perspectives on data quality. The first focuses on the **conceptual dimensions of data quality**, helping define what “good quality data” means and the types of issues that can arise. The second focuses on the **data science project lifecycle**, showing when and where these checks should be applied in practice. Considering both views is important while the dimensions help ensure that all aspects of data quality are covered, the lifecycle perspective helps embed these checks systematically throughout a project rather than treating data validation as a one-off step.

---

## **Checks by data quality dimension**

**Data quality is not a single validation step but a **continuous process embedded throughout the entire data science lifecycle**, from data acquisition to model monitoring in production.**

| **Data Quality Dimension** | **Description** | **Data Quality Checks** | **Examples** |
| --- | --- | --- | --- |
| **Accuracy** | Data correctly represents real-world values and reflects the truth.  Look closely at each data field to see if the values look plausible, e.g. the height of a person recorded as 15 cm is clearly wrong. | * Range / threshold checks * Outlier and anomaly detection * Sudden drops / spikes in counts | * Age must be between 0 and 120. * Daily vaccination records suddenly drop from 20,000 to 500. * A patient recorded as 1500 kg weight. |
| **Completeness** | All required fields are populated and missingness is within acceptable thresholds, e.g. treatment information might only be populated for those receiving treatment. | * Null / missing value checks * Mandatory field validation * Missingness thresholds (warn / fail rules) * Field-level coverage monitoring (e.g. provider counts) | * NHS number cannot be null for patient records. * Date of vaccination must be present if vaccinated\_flag = TRUE. * Missing ethnicity increases from 5% to 40% between months. * Expected 100 GP practices submitting data but only 70 appear this week. |
| **Validity** | The extent to which data conforms to the expected format, type, range and schema constraints. | * Expected / needed data type checks * Domain checks (allowed values) * Regex / format validation (e.g. NHS number patterns) * Detection of added, removed, or renamed columns (schema drift) | * Age stored as integer not string. * Gender must be in {Male, Female, Other, Unknown}. * NHS number matches 10-digit checksum format. * Pipeline fails because column `vaccination_date` renamed to `vaccine_date`. |
| **Uniqueness** | No unintended duplicate records; each entity appears once.  Also, duplication exists when two records refer to the same entity (e.g. a patient) even if some of the data fields within those records, like post code or recorded ethnicity, do not match. These are harder to spot. | * Duplicate row checks * Apply business-key deduplication rules (your assumptions to dissambiguate) | * Same NHS number + vaccination date appearing twice. * Two records with same NHS number but slightly different postcode. * Same patient + vaccine type + date recorded twice. |
| **Integrity** | Data does not contradict itself across systems, time, or fields. Relationships between datasets are correct and preserved. | * Cross-field consistency checks (e.g., total = sum of parts, no male pregnancies) * Referential integrity checks, (e.g. the first characters in a postcode should correspond to the locality of the address) * Join consistency checks (detect orphan records) * Distribution checks over time to detect unexpected shifts | * No male pregnancies are recorded * A patient is discharged before being admitted. * A patient\_id exists in vaccination table but not in patient table. * Total vaccinations ≠ sum of regional vaccinations. |
| **Timeliness** | Data is available when expected and reflects the required time window.  Some details can become outdated over time (e.g. old addresses or job titles). | * Freshness checks (does the data corresponding to the period of interest) * Detection of stale or outdated data (timestamp validation) | * Conclusion for next year are made based on uptake probabilities from 10 years ago. * Address last updated 15 years ago. |

---

## **Data Quality activities by Data Science project lifecycle**

Data quality isn’t a one-off task - it must be embedded at **every stage** of the DS lifecycle.

| **Stage in Data Science Lifecycle** | **Data Quality Activities** |
| --- | --- |
| **Data Scoping & Acquisition** | 17 7c59cc94-ce01-4316-84f6-3a4d086ee733 incomplete Check source definitions, metadata, and business meaning.  18 590c9ca0-4012-468d-b8da-2a51cd9b30b9 incomplete Validate the initial schema: data types, ranges, and required fields.  19 69127064-4175-412f-b2cf-b269cd567b61 incomplete Confirm data availability, refresh frequency, and known limitations. |
| **Data Ingestion & Preprocessing** | 20 2d7c2072-c42b-43c9-901d-9418ca6c98c3 incomplete Run automated checks for schema drift, nulls, duplicates, and invalid values.  21 1335ae83-bca1-4575-b029-d75ce1d6c158 incomplete Apply transformations that enforce data types, formats, and ranges. |
| **Exploratory Data Analysis (EDA)** | 22 88a3e00b-3b13-4f33-9671-f9db4e5ce9b1 incomplete Look for unexpected patterns, outliers, spikes, and missingness.  23 b3f1251b-2f73-478f-985c-f9e14e92bbf1 incomplete Check for distribution shifts or categorical imbalance.  24 ad58bc79-a720-4ec1-99d5-47e0cdae8eba incomplete Validate assumptions about the data before modelling. |
| **Feature Engineering** | 25 6ea72269-0da3-46c6-a806-49991c5749a5 incomplete Ensure engineered variables reflect real business logic (e.g. dates, age ranges).  26 d59dd59c-0e9b-454c-8e50-44dda92bc27b incomplete Check for inconsistent derivations or faulty calculations.  27 504de201-d267-452e-a2ee-472a3c8100d6 incomplete Check that new features behave consistently across time periods and groups. |
| **Model Training & Validation** | 28 fda6cd11-24dd-4950-85e6-3982b21e4050 incomplete Validate training / validation / test splits for representativeness.   29 91101982-0b2a-4941-9252-df2dd341a306 incomplete Ensure no pipeline steps introduce new inconsistencies. |
| **Deployment & Monitoring** | 30 cb51d2ff-f470-451f-ad25-abba595057e4 incomplete Monitor live data quality over time (key data quality metrics).  31 49579fcb-63be-4e52-bd2c-fc7fdf5096a7 incomplete Alert when production data violates expectations.  32 54c17801-599d-43ef-99f8-80de53ed4328 incomplete Validate that model inputs remain within trained bounds. |

Resources to check out:

* [Vizdataquality](https://pypi.org/project/vizdataquality/): a Python package for visualizing data quality, and has two main parts. One is software that helps you comprehensively profile and investigate data quality using this workflow from the [6-step Data Quality Method](https://github.com/royruddle/6-step-data-quality-method)
* [Pandas profiling](https://pypi.org/project/pandas-profiling/): Great for doing quickly a very comprehensive data quality analysis with minimal setup