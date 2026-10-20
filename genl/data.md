# Data Analysis · 14%

## Ask what could distort the comparison

Before comparing models, inspect the dataset's unit of observation, sampling, missingness, class distribution, duplicate rate and temporal coverage. Ask whether the evaluation data represents the intended users. Clean-looking averages can conceal leakage, selection bias or a failing subgroup.

## Prepare data without erasing meaning

Inspect missing values before filling them. Numerical imputation might use a training-set median; categorical values may need an explicit unknown category. Missingness itself can be informative. Scale inputs when methods depend on magnitudes or distances. Fit transformations only on training data.

Classical text pipelines may lowercase, remove stop words, stem/lemmatize and create TF-IDF features. A pretrained transformer normally expects its own tokenizer and suitable original text. Blindly stripping negation, punctuation or case can destroy meaning. Stemming uses rule-based shortening; lemmatization seeks a vocabulary base form.

Duplicates can bias counts and leak between train/test sets. Outliers can be errors or rare legitimate events; investigate before removing them. For imbalance, consider class weights or resampling on the training set, then evaluate on the intended deployment distribution.

## Statistics to remember

Mean is sensitive to extreme values; median is more robust. Variance/standard deviation measure spread; standard deviation uses the original units. Quantiles describe distribution positions. Correlation measures association and does not establish causality; zero linear correlation does not rule out nonlinear relationships.

**R² = 1 − residual sum of squares / total sum of squares.** Relative to the evaluation target mean baseline, 1 means perfect fit; 0 matches that baseline; negative values mean worse squared error. R² is not accuracy. MAE is interpretable in target units; MSE penalizes large errors more strongly; RMSE returns to target units.

Confidence intervals express estimation uncertainty under their assumptions. A p-value is not the probability that a hypothesis is true, and statistical significance does not imply practical importance. A small effect measured on huge data can be significant but operationally irrelevant.

## Pick the picture for the question

| Question | Useful chart |
|---|---|
| How does a quantity change over time? | Line chart |
| Which category is larger? | Bar chart |
| What is the distribution? | Histogram or density plot |
| How do group medians/spreads compare? | Box plot |
| Do two numeric variables move together? | Scatter plot |
| Which labels are confused? | Confusion-matrix heatmap |

Label units, denominators and sample sizes. Avoid truncating bar axes in a way that exaggerates differences. Show uncertainty where comparisons depend on estimates. PCA is a linear projection; t-SNE/UMAP visualizations can reveal local structure but apparent islands are not proof of true classes or reliable global distances.

## GPU data science roles

**cuDF** provides GPU dataframe operations; **cuML** supplies GPU ML algorithms; **cuGraph** handles graph analytics; **CuPy** provides NumPy-like GPU arrays. RAPIDS is the broader GPU data-science ecosystem. GPU acceleration helps appropriate large parallel workloads; data transfer, unsupported operations and small inputs can erase the benefit. Measure end-to-end time rather than one kernel.

## Worked decision

A classifier achieves 98% accuracy on a dataset with 98% negatives. Predicting negative for every input achieves the same score. Inspect the confusion matrix and positive-class recall/precision before concluding it is useful. If false negatives dominate the cost, choose a threshold using validation data and measure that tradeoff.

## Recall before looking

Select a chart for latency distribution and one for weekly request volume. Why might aggressively cleaned text hurt a sentiment model? What does negative R² mean?

<details>
<summary>Check your explanation</summary>

Use a histogram for latency distribution and a line chart for the weekly trend. Removing negation or meaningful case/punctuation can alter sentiment and depart from pretrained inputs. Negative R² means greater squared error than the evaluation-set mean baseline.

</details>

## An EDA sequence you can explain

Begin by defining what one row represents: a customer, document, interaction or event. Count unique entities as well as rows. Inspect schema, types, units, time ranges, category values and missingness. Examine distributions and group slices before deciding which transformations are reasonable.

A useful sequence is **understand the unit → validate records → inspect distributions → compare segments → form a hypothesis → test it**. EDA generates possible explanations; a chart alone does not establish them. Document transformations so a comparison can be reproduced.

Suppose satisfaction improves from 70% to 80% across all requests. If easy requests rose sharply as a share of traffic, the improvement may reflect request mix rather than better behavior. Compare within comparable groups and report their sample sizes. Aggregates can move differently from their component groups when group proportions change.

## Missingness, outliers and transformations

Missing completely at random means absence is unrelated to observed or unobserved values. Missing at random allows dependence on observed information; missing not at random depends on the missing value or unobserved causes. These are assumptions about the process, not labels that can always be proven from a table. Dropping all incomplete rows can remove a particular population disproportionately.

For a skewed variable such as income, median imputation may be more robust than mean imputation, but it still reduces variability and can introduce bias. A missingness indicator may help where absence carries information. Never impute the target for evaluation and pretend the resulting labels are observed truth.

A box plot's box usually spans the first to third quartile; the line marks the median. Under a common convention, whiskers extend to observations within 1.5 interquartile ranges and more extreme observations are drawn separately. These points are candidates for inspection, not automatic errors. A real rare event may be the most important case in the task.

Data augmentation creates training variations: paraphrases for text, transformations for images or other task-appropriate changes. Preserve labels and meaning. Oversampling or synthetic examples belong inside the training procedure, not across the entire dataset before splitting. Otherwise related samples can leak into evaluation.

## A numerical comparison of regression errors

Imagine absolute prediction errors of 1, 1 and 4 units. **MAE = (1 + 1 + 4)/3 = 2**. **MSE = (1² + 1² + 4²)/3 = 6**. **RMSE = √6 ≈ 2.45**. The larger error has a stronger influence on MSE/RMSE, which matters when large mistakes are disproportionately costly.

For R², suppose the observed targets' total squared deviation from their mean is 100. A model with squared residuals totaling 40 has **R² = 1 − 40/100 = 0.60**. Residuals totaling 130 give **R² = −0.30**. If targets are constant, the ordinary denominator is zero and implementations need special handling; do not apply the ratio blindly.

Pearson correlation describes linear association; Spearman correlation describes rank-based monotonic association. Both can be distorted by sampling and confounding. A common cause can influence two variables, producing correlation without one causing the other.

## Reading plots and benchmarking data pipelines

A histogram's bin choice changes apparent shape; inspect more than one reasonable view. A line chart needs meaningful time ordering and comparable intervals. A scatter plot can reveal curvature or clusters hidden by a single correlation value. Label normalization: counts, percentages and rates answer different questions.

For GPU data processing, compare the same operations on the same data and include loading/transfers where they belong in the user-visible task. Record warm-up, input size and repeat variation. A kernel benchmark may exclude the largest real cost. cuDF dataframe operations and cuML estimators can form part of the same workflow, but compatibility and algorithm coverage still need checking.

**Recall:** why might deleting every outlier worsen a fraud detector? Why is a 0.01 p-value insufficient to decide deployment? Why should resampling happen within training folds?

<details>
<summary>Check the additional concepts</summary>

Rare extreme cases may be the actual target. A p-value does not describe practical benefit, cost, safety or all sources of bias. Training-fold resampling avoids exposing held-out examples or their synthetic relatives during development.

</details>

## Primary references

[scikit-learn preprocessing](https://scikit-learn.org/stable/modules/preprocessing.html), [scikit-learn model evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html), [RAPIDS documentation](https://docs.rapids.ai/), [Matplotlib tutorials](https://matplotlib.org/stable/tutorials/index.html).
