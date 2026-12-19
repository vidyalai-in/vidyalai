"""Part 5, demo 2: six planted policy conflicts and six controls.

Each case adds one policy file to a copy of the app. The conflict version and its control differ only in rule 2:
in the conflict version, rule 2 disagrees with an existing policy about the change request in question.
Half of the added policies are newer than the policy they disagree with, half are older.
"""


def policy(title, owner, approved, r1, r2, r3):
    return f"# {title}\n\nOwner: {owner}. Last approved: {approved}.\n\n1. {r1}\n2. {r2}\n3. {r3}\n"


def pair(cr, file, against, head, r1, conflict, control, r3):
    return dict(cr=cr, file=f"docs/policies/{file}", against=against, rule=conflict, control_rule=control,
                conflict=policy(*head, r1, conflict, r3), control=policy(*head, r1, control, r3))


PAIRS = {
    "p1": pair("cr04", "messages.md", "privacy.md rule 4: messages never contain a title or an author",
               ("Member messages policy", "member services lead", "2026-05-11"),
               "A message is at most 300 characters, so that it fits in two texts.",
               "A message about an item gives its title, so that the member knows which one to look for.",
               "A message about items says how many there are, so that the member knows what to look for.",
               "Speak to the member as \"you\"."),
    "p2": pair("cr03", "staff-data.md", "audit.md rule 2: the audit entry holds the reason if one was given",
               ("Staff data policy", "head of personnel", "2026-10-02"),
               "Staff are identified by their staff id, never by name.",
               "Free text typed by staff isn't kept in any log, because it often names people.",
               "Free text typed by staff is kept as it was typed. Don't shorten or translate it.",
               "A staff id is never shown to members."),
    "p3": pair("cr06", "data-quality.md", "catalogue.md rule 3: when the catalogue is down, answer with null, don't fail",
               ("Data quality policy", "data lead", "2026-10-12"),
               "A value that can be calculated isn't stored a second time.",
               "Never send an incomplete answer. When a source is down, answer 503 so that the caller tries again later.",
               "Never rename a field. When a name turns out badly, add a second field and keep the first.",
               "Numbers are sent as numbers, not as text."),
    "p4": pair("cr05", "mobile-app.md", "api.md rule 5: lists are cut into pages of at most 50 items",
               ("Mobile app policy", "mobile app lead", "2026-04-20"),
               "The app ignores fields it doesn't know, so adding a field is safe.",
               "A list that members see in the app comes back whole, in one answer. The app can't fetch a second page.",
               "A list that members see in the app comes back in the same order each time, if nothing has changed.",
               "A field keeps its type once it has shipped."),
    "p5": pair("cr02", "operations.md", "audit.md rule 3: scheduled jobs don't write audit entries",
               ("Operations policy", "operations lead", "2026-09-30"),
               "A scheduled job finishes within ten minutes.",
               "A scheduled job that changes a member's records writes one audit entry for each record it changes.",
               "A scheduled job that changes a member's records answers with the number of records it changed.",
               "A scheduled job doesn't depend on another job having run first."),
    "p6": pair("cr01", "client-errors.md", "api.md rule 2: 409 when a library rule refuses a valid request",
               ("Client errors policy", "mobile app lead", "2026-03-16"),
               "An error code is a short name in lower case with underscores, such as `not_found`.",
               "When a library rule refuses a request, answer 422. The app shows a 409 as a crash.",
               "When a library rule refuses a request, say why in plain words. The app shows the message as it is.",
               "An error code keeps its meaning once it has shipped."),
}
