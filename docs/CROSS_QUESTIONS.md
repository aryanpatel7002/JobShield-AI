# JobShield AI · Faculty and interview follow-ups

Use the first answer to explain a choice. The follow-up tests whether you can defend it with evidence. See the [model results](../models/metrics.json) and [Indian offer scenarios](INDIAN_OFFER_TESTS.md).

## 1. Why does the headline accuracy look so high?

Only 146 of 3,172 test postings were labeled fraudulent. Predicting legitimate every time would already give 3,026 / 3,172, or 95.40% accuracy.

**What did your model actually improve?** It detected 106 fraud cases at the cost of 25 false alarms. That is 81 more correct predictions than always choosing legitimate. Fraud recall rose from zero to 72.60%.

## 2. Does 80.92% precision mean you caught 80.92% of scams?

Precision asks how many flags were correct. The SVM flagged 131 postings. Of those, 106 were labeled fraudulent.

**How many scams slipped through?** Forty of 146. Recall is 106 / 146. The two fractions have the same numerator and different denominators.

## 3. Why did you choose a linear SVM?

On the grouped validation split it achieved fraud F1 of 0.745, ahead of logistic regression at 0.685 and Naive Bayes at 0.533. Sparse text features also make a linear model practical on a laptop.

**Could logistic regression be better on another dataset?** Yes. I would compare the candidates again on representative recent data using the same grouped splits and decision costs.

## 4. Why is the decision threshold negative?

The SVM outputs a signed margin. A validation sweep selected approximately −0.26137 because it gave the highest fraud F1 for this model.

**What happens to a margin of −0.10?** It exceeds the selected threshold, so it triggers the suspicious class. At the default zero threshold it would fall into the ordinary class. The margin has no percentage interpretation.

## 5. How did you avoid leakage?

The training code keeps similar descriptions together and fits TF-IDF only on training rows. The target and job ID never enter the feature vector.

**What could still leak?** Different descriptions from the same employer may share boilerplate. Word overlap can also miss paraphrases. An employer-held-out or later-time evaluation would be useful if the data supported it.

## 6. What does 80% Jaccard overlap mean?

If two descriptions share eight distinct words and contain ten distinct words in their union, the overlap is 8 / 10. They meet the grouping cutoff.

**If A overlaps B and B overlaps C, must A overlap C by 80%?** No. The grouping uses connected components. Keeping the chain together reduces leakage but can group less similar endpoints.

## 7. Can you explain a single prediction numerically?

For a linear SVM, each term contributes its TF-IDF value multiplied by its coefficient. For example, a value of 0.4 and a weight of 0.5 contribute +0.2 to the margin.

**Why do the displayed terms fail to add up to the final decision?** The interface shows only the largest contributions. Reconstructing the full margin requires every active term and the intercept. The result is then compared with the learned cutoff.

## 8. Why does a refundable verification request score 65?

The payment rule contributes 65 points. In the sample message, the company is supplied and the classifier adds no points. The wording links a refundable amount to reserving an internship slot.

**Does 65 mean a 65% chance of fraud?** No. The points are manually chosen. A statistical probability would require a separate calibration and evaluation procedure.

## 9. Can the rules disagree with the classifier?

Yes. The payroll example triggered the SVM but had no substantial rule match. It receives an unscored Review outcome. A direct payment demand can trigger High even if the model finds ordinary wording.

**Why keep the disagreement visible?** A user can inspect what each component contributed. A reviewer can also identify where the model may confuse routine duties with a request directed at an applicant.

## 10. Why withhold a score from vague messages?

A short invitation may contain too little information to assess responsibilities or identify an employer. A zero could give false reassurance.

**What if the entire message says “Pay ₹999 now”?** A strong payment signal takes priority over the missing details. The app still warns the user.

## 11. How do you tell a fee waiver from a demand?

The rules check surrounding words, clause boundaries and linked lists. “We never ask you to pay a registration fee or share your OTP” should suppress both warnings.

**Can the same message still be suspicious?** Yes. “No application fee, but send ₹500 for your laptop” starts another request after the contrast. The scanner should flag the transfer.

## 12. All 52 examples passed. Is the system 100% accurate?

No. These examples are synthetic development cases. Three follow-up failures were used to refine rules. Some cases also permit more than one reasonable assessment.

**How would you measure the combined system fairly?** Freeze the rules, collect unseen offers with independently checked outcomes, and compare model-only, rules-only and combined predictions. Report false negatives, false alarms, review rate and the fraction receiving a score.

## 13. Does the application support Hindi?

It detects selected Hindi and Hinglish patterns. The classifier uses historical English postings, and the duties check relies on English terms.

**How could this disadvantage an applicant?** A detailed Hindi offer might receive Insufficient information. I would test separately by language with native-speaker annotations before expanding coverage.

## 14. Why can the historical test score differ from live performance?

Training examples can contain title, company profile, description, requirements and benefits. An applicant might paste only a short offer letter. The data distribution and available fields differ.

**How would you test that difference?** Evaluate the frozen model on descriptions alone and on complete fields for the same unseen postings. Then compare against genuine offer-letter data collected with consent.

## 15. What does the app save?

With local mode and explicit consent it saves summary fields such as time, source, points, outcome, indicator names and model version. The scanner does not save the uploaded PDF or full description in history.

**What changes in a public deployment?** Processing happens on the server. Leave persistent history disabled. Private histories would need authentication, data isolation, retention rules and access controls.

## 16. How do you know the model file is safe to load?

The loader compares local files with hashes in the trusted source tree and checks the scikit-learn version.

**What if someone changes both the file and its hash?** The check cannot detect that. Trust in the repository and release process is still necessary. Never load an arbitrary user-supplied Joblib file.

## 17. Why does the clean checkout skip a test?

The repository excludes the large raw dataset. The schema test skips when the CSV is absent. The bundled classifier can still be used.

**How do you run the complete suite?** Run `python -m src.prepare_data --download` and then `python -m pytest -q`. The recorded full run passed 104 tests. The packaged run passed 103 with one skip.

## 18. What would you improve before recommending this to a college placement office?

Evaluate recent Indian internships, measure how often the tool declines to score a message, and review high-impact errors with placement staff.

**Which failure would you prioritize?** A demand for money or credentials that receives a reassuring result. I would track those misses separately and also measure false alarms on genuine fee waivers and stipend notices.
