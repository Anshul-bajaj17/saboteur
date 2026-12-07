"""D26 item 2: in the public cut, every model-written free-text field is withheld and marked as such. A withheld
value is {"withheld": <what>, "sha256": <hex of the original, UTF-8>}, so the record keeps its shape, says what is
missing, and lets anyone holding the original check it. <what> is "model-written text" for the models' answers, and
names the kind otherwise ("QNX documentation text", "measured time", "model response", ...). Standard library only."""
import hashlib

WHAT = 'model-written text'
SHOWN = f'(withheld: {WHAT})'


def is_withheld(x):
    return isinstance(x, dict) and set(x) == {'withheld', 'sha256'} and isinstance(x['withheld'], str) \
        and isinstance(x['sha256'], str)


def shown(x):
    """How the report shows a withheld value."""
    return f"(withheld: {x['withheld']})"


def withhold(x, what=WHAT):
    """The marker for x (None stays None; a marker stays as it is)."""
    if x is None or is_withheld(x):
        return x
    return {'withheld': what, 'sha256': hashlib.sha256(str(x).encode('utf-8')).hexdigest()}
