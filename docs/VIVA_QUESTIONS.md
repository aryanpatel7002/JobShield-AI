# JobShield AI · 30 viva questions

### 1. What problem does JobShield address?

It highlights recruitment language that deserves independent checking.

### 2. What is supervised learning?

A model learns from examples paired with known labels.

### 3. What is the target?

The fraudulent column uses 1 for fraud and 0 for legitimate.

### 4. Why exclude job_id?

An identifier can encode collection order without describing the role.

### 5. What is NLP?

Natural language processing turns human language into information that software can analyze.

### 6. Why keep the word no?

No registration fee reverses a payment warning, while no interview can be concerning.

### 7. What does TF-IDF measure?

It combines word frequency with a discount for words that occur in many documents.

### 8. What is a bigram?

Two consecutive tokens, such as registration fee.

### 9. Why use sparse matrices?

Most vocabulary terms are absent from each posting. Storing nonzero entries saves memory.

### 10. What is data leakage?

Information from evaluation examples improperly influences training, making results look better.

### 11. How do you reduce duplicate leakage?

Group similar descriptions by word-set overlap and assign entire groups to one partition.

### 12. What is Jaccard similarity?

The number of shared items divided by the number of distinct items across both sets.

### 13. Why stratify?

It aims to keep class proportions similar across partitions.

### 14. Why three partitions?

Fit on train, choose settings on validation, then estimate final performance on test.

### 15. What is a baseline?

A simple reference. The majority classifier labels every posting legitimate.

### 16. How does logistic regression work?

It learns a weighted linear score and uses a sigmoid to map it to a class estimate.

### 17. What is naive about Naive Bayes?

It assumes features are conditionally independent given the class.

### 18. What is a linear SVM?

A classifier that learns a separating hyperplane while trading off margin width and errors.

### 19. Why use class weights?

They increase the training penalty for mistakes on the rare fraud class.

### 20. Why can accuracy mislead?

A model can be correct on the majority while missing every fraud case.

### 21. What is precision?

Of all postings flagged by the classifier, the fraction actually labeled fraud.

### 22. What is recall?

Of all fraud-labeled postings, the fraction detected.

### 23. What is F1?

The harmonic mean of precision and recall. A low value in either pulls it down.

### 24. Why change the threshold?

Lowering the cutoff can reduce missed fraud at the cost of extra false alarms.

### 25. What does average precision summarize?

Precision across different recall levels, weighted by increases in recall.

### 26. Is 80 risk points an 80 percent probability?

No. Points combine chosen rule weights and a model decision without calibration.

### 27. How do you explain the SVM?

Multiply each nonzero TF-IDF feature by its learned coefficient and inspect signed contributions.

### 28. Why use rules alongside ML?

A specific payment request can trigger a clear action even if the wording is rare in training.

### 29. How is privacy handled?

The local app processes PDFs in memory. Only consented summaries go to SQLite.

### 30. What would you improve first?

Collect recent regional examples with consent and separately evaluate rules, model and combined decisions.
