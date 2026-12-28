"""Normalize the fixed Focus catalogue and preserve structural tags as format features."""
from .constants import FOCUS_OPTIONS, FOCUS_ALIASES, FORMAT_FEATURE_ALIASES


def normalize_focus(values, strict=True):
    tags, features = [], []
    for value in values:
        if value in FORMAT_FEATURE_ALIASES:
            feature = FORMAT_FEATURE_ALIASES[value]
            if feature not in features:
                features.append(feature)
            continue
        if value in FOCUS_OPTIONS:
            label = value
        elif value in FOCUS_ALIASES:
            label = FOCUS_ALIASES[value]
        elif strict:
            raise ValueError('Choose Focus from the fixed list; unknown label: ' + value)
        else:
            continue
        if label and label not in tags:
            tags.append(label)
    return tags, features
