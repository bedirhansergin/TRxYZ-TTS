"""One owner of written-form normalization: the selected EMA frontend."""
from .pronunciation import normalize as apply_dictionary

def prepare_ema_text(text, dictionary=None):
    # Do not expand numbers/dates here; EMA and LiteRT each own that stage.
    # Single-pass replacement deliberately avoids recursively expanding aliases.
    return apply_dictionary(text, dictionary)
