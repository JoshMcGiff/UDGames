"""ga_helpers: shared code of the Irish rules (langs/ga).

helpers/<module>.py   code shared by several feature files (and the Retagger), moved VERBATIM from
                      the original bank's <module>.py. Each file mirrors its source module's namespace for the moved names
                      (some names mean different things in different source modules, e.g. LENITABLE in case_rules and
                      clause_rules, so they are not merged into one flat file).
this file             rule(): evaluates a moved rule exactly like rulebank.evaluate; needs_v2_exempt() for the YAML guard."""

# rule names v2_exempt has a branch for (by the last part of the id; plus any name containing "nummod"). A YAML rule
# cannot go through v2_exempt, so the adapter refuses a YAML rule with one of these names: it must be a Python rule.
V2_EXEMPT_NAMES = {"adjective_before_noun_any", "rule_table_soft", "rule_table", "harmony", "bare_stem_np", "unknown_verb", "form_invalid",
                   "do_before_vowel_name", "go_maith_liom", "adj_gender", "no_subject", "hprefix", "bare_possessor_genitive",
                   "gen_modifier_nominative", "vn_genitive", "na_singular_noun", "na_singular", "na_wrong_noun", "manner_needs_go",
                   "double_subject", "gen_object_of_verb", "relative_bi", "bi_noun_predicate"}


def needs_v2_exempt(rid):
    last = rid.split(".")[-1]
    return last in V2_EXEMPT_NAMES or "nummod" in last


def rule(rid, find, message, holds=None, skip=None):
    """-> check(sent, pack) for a moved rule, with exactly the semantics of rulebank.evaluate (reliable=None):
    for each instance of find(sent): drop it if v2_exempt('ga.' + rid, ...) (rulebank's V2_EXEMPT hook); drop it if skip()
    gives a reason (n/a); keep it if holds() is false, with message(sent, instance) (or the message itself if a string)."""
    from ga_helpers.grammar_rules import v2_exempt

    def check(sent, pack):
        out = []
        for inst in find(sent):
            if v2_exempt("ga." + rid, inst, sent):
                continue
            if skip is not None and skip(sent, inst):
                continue
            if holds is not None and holds(sent, inst):
                continue
            out.append((rid, message(sent, inst) if callable(message) else message))
        return out
    return check
