import numpy as np


def contributions(pipe, text):
    """Return signed terms in the margin, or in NB log odds, excluding the intercept."""
    vectorizer, model = pipe.steps[0][1], pipe.steps[1][1]
    row = vectorizer.transform([text])
    if hasattr(model, "coef_"):
        weights = model.coef_[0]
    else:
        weights = model.feature_log_prob_[1] - model.feature_log_prob_[0]
    values = row.data * weights[row.indices]
    names = vectorizer.get_feature_names_out()
    return [(str(names[row.indices[i]]), float(values[i]))
            for i in np.argsort(-abs(values))[:8]]
