"""Part 11 (c11): the planted bugs, written for this article by the AI writing agent.

Each plant edits ONE spot inside the lines a real upstream fix added (so the bug is part of the
pull request's own diff). `old` must occur exactly once in the gold (fixed) file; `new` replaces it.
`cls` is the bug class; `desc` is the rubric a finding must match to count as detecting the bug.
Ground-truth line ranges are computed from where `new` lands in the planted file (see c11_review).
"""

PLANTS = {
    "astroid-callable-narrowing": dict(
        file="astroid/constraint.py", cls="wrong condition",
        old="if isinstance(inferred, bases.Instance) and not helpers.has_known_bases(",
        new="if isinstance(inferred, bases.Instance) and helpers.has_known_bases(",
        desc="CallableConstraint.satisfied_by returns True for every instance whose bases ARE known "
             "(the `not` was dropped), so callable(x) never narrows away non-callable instances."),
    "click-pager-params-less-detect": dict(
        file="src/click/_termui_impl.py", cls="swallowed error",
        old="        env_tokens = less_env.split()\n",
        new="        env_tokens = []\n",
        desc="When LESS can't be parsed by shlex, the except branch drops LESS entirely instead of "
             "falling back to whitespace splitting, so a -R in LESS is ignored (colors lost)."),
    "dateutil-isoparse-strict-digits": dict(
        file="src/dateutil/parser/isoparser.py", cls="wrong condition",
        old="if len(digits) != n or not digits.isdigit():",
        new="if len(digits) > n or not digits.isdigit():",
        desc="_parse_digits accepts FEWER than n digits (len > n can never be true for a slice), so "
             "truncated fields such as a one-digit minute are accepted instead of rejected."),
    "sqlglot-snowflake-show-semantic": dict(
        file="sqlglot/parsers/snowflake.py", cls="wrong condition",
        old="        if not show or self._curr:\n",
        new="        if not show and self._curr:\n",
        desc="_parse_show uses `and` instead of `or`: a SHOW that parses but leaves trailing tokens is "
             "returned with the rest silently dropped, and a failed parse at end of input returns None, "
             "instead of falling back to a Command."),
    "sqlglot-tsql-extract-dow-doy": dict(
        file="sqlglot/generators/tsql.py", cls="off-by-one",
        old="            result: exp.Expr = (days + 1) % 7\n",
        new="            result: exp.Expr = days % 7\n",
        desc="Zero-based day of week is computed as days % 7 instead of (days + 1) % 7; since "
             "0001-01-01 was a Monday this numbers Monday as 0 instead of Sunday, off by one day."),
    "sympy-rsolve-hyper-divisors": dict(
        file="sympy/solvers/recurr.py", cls="off-by-one",
        old="        for k in range(min(mult, left) + 1):\n",
        new="        for k in range(min(mult, left)):\n",
        desc="_monic_divisors loops range(min(mult, left)) and never uses a root's full multiplicity, "
             "so divisors such as (n + 1)**2 are never tried (and degree-0 cases yield nothing)."),
    "toolz-dissoc-factory": dict(
        file="toolz/dicttoolz.py", cls="missing check",
        old="        for key in keys:\n            if key in d2:\n                del d2[key]\n",
        new="        for key in keys:\n            del d2[key]\n",
        desc="In the update-then-delete branch the `if key in d2` check is gone, so dissoc raises "
             "KeyError for a missing key (the docstring says missing keys are ignored) when few keys "
             "are removed from a large dict."),
    "cachetools-stacked": dict(
        file="src/cachetools/_cached.py", cls="missing call",
        old="            cache.clear()\n\n    functools.update_wrapper(wrapper, func)\n    wrapper.cache_clear = cache_clear\n    return wrapper\n\n\ndef _unlocked(",
        new="            cache.clear()\n\n    wrapper.cache_clear = cache_clear\n    return wrapper\n\n\ndef _unlocked(",
        anchor="def _locked(func, cache, key, lock):",
        desc="_locked (the lock=..., no info path) no longer calls functools.update_wrapper, and the final "
             "update_wrapper in _wrapper was removed by this change, so @cached(..., lock=...) functions "
             "lose __name__, __doc__ and __wrapped__."),
    "toolz-accumulate": dict(
        file="toolz/itertoolz.py", cls="wrong condition",
        old="    if initial == no_default:\n",
        new="    if not initial or initial == no_default:\n",
        desc="A falsy initial value (0, '', []) is treated as 'no initial', so accumulate(add, seq, "
             "initial=0) skips the initial element."),
    "sqlparse-real-name": dict(
        file="sqlparse/sql.py", cls="wrong logic",
        old="            if tok.match(T.Punctuation, '.'):\n                dot_idx = idx\n",
        new="            if tok.match(T.Punctuation, '.'):\n                dot_idx = idx\n                break\n",
        desc="The loop breaks at the FIRST dot, so for a.b.c get_real_name returns b, not c (the comment "
             "says the component after the last dot)."),
    "humanize-fractional": dict(
        file="src/humanize/number.py", cls="wrong logic",
        old='        return f"{whole_number + numerator:.0f}"\n',
        new='        return f"{whole_number:.0f}"\n',
        desc="When the fraction rounds up to 1/1 (e.g. 2.9999999) the numerator is not added, so the "
             "result is 2 instead of 3."),
    "tomlkit-comma-first": dict(
        file="tomlkit/items.py", cls="wrong condition",
        old='        if indent is not None and "," in indent.s:\n            # Comma-first style',
        new='        if indent is None or "," in indent.s:\n            # Comma-first style',
        desc="The comma-first check is `indent is None or ...`, so when the new item has no indent (e.g. "
             "inserting at position 0) it gets comma=None and runs into the next item: insert(0, 9) on "
             "[1, 2] renders [91, 2]."),
    "mistune-deflist-indent": dict(
        file="src/mistune/plugins/def_list.py", cls="off-by-one",
        old='DD_START_RE = re.compile(r"^ {0,3}:[ \\t]+", re.M)',
        new='DD_START_RE = re.compile(r"^ {0,4}:[ \\t]+", re.M)',
        desc="DD_START_RE allows 4 leading spaces ({0,4}) while DEF_PATTERN and DD_MARKER_RE allow 3; "
             "a line indented 4 spaces is a continuation (or code), but is split off as a new definition."),
}

CLEAN = ["sqlglot-doris-modify-comment", "sympy-cse-bound-scopes", "tomlkit-arrays-edit-composite",
         "mistune-quote-gt", "toolz-interpose", "cachetools-rr-empty", "sqlglot-clickhouse-array-join-exprs"]

# PR titles: the upstream commit subjects, with merge-commit subjects (which name contributors'
# accounts) and tool tags replaced by a plain description.
TITLES = {
    "mistune-deflist-indent": "Allow definition list markers indented by up to three spaces",
    "mistune-quote-gt": "Keep a trailing > when rendering block quotes to Markdown",
    "toolz-accumulate": "Fix accumulate on an empty sequence without an initial value",
    "toolz-dissoc-factory": "Faster dissoc, with a factory argument",
    "sqlglot-tsql-extract-dow-doy": "fix(tsql): translate PostgreSQL DOW and DOY extraction (#9376)",
}
