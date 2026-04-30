"""Map content text to an icon name using keyword matching.

Deterministic — no AI needed. Same input always picks the same icon. The
keyword list is hand-tuned for business deck content; adding a new keyword
takes 5 seconds and ships immediately.

Order matters: we check more-specific keywords first (e.g. "team meeting"
before "team"). When nothing matches, return 'circle' as a neutral default.
"""

import re

# (keywords_regex, icon_name) — checked in order, first match wins.
_RULES: list[tuple[str, str]] = [
    # === Specific patterns FIRST (more specific keywords win over general ones) ===

    # Retention / churn-related percentages — must match before generic 'revenue'
    (r"\b(retention|churn|nrr|conversion|conversion.?rate)\b", "percent"),

    # Time periods / durations (before generic time/calendar rules)
    (r"\b(payback period|payback|tenure|duration)\b", "clock"),

    # Hiring / people additions — must match before generic 'tech/infrastructure'
    (r"\b(hire|hiring|hired|recruit|recruiting|onboard|onboarding|new.?hire)\b", "user-plus"),
    (r"\b(team|teams|squad|group|people|staff|headcount|employees)\b", "users"),
    (r"\b(customer|customers|user|users|client|clients|audience)\b", "user"),

    # Specific tech terms before generic categories
    (r"\b(integration|integrations|webhook|api|sdk|connector)\b", "code"),
    (r"\b(mobile|app|ios|android|smartphone|phone)\b", "smartphone"),
    (r"\b(database|warehouse|sql|nosql|residency|storage)\b", "database"),

    # === General categories ===

    # Money / finance
    (r"\b(revenue|arr|mrr|sales|earning|profit|income|dollar|\$|usd|inr|eur)\b", "dollar-sign"),
    (r"\b(growth|growing|grew|increase|up|gain|surge|rise|rising)\b", "trending-up"),
    (r"\b(decline|declined|decrease|down|drop|fall|falling|loss|lost)\b", "trending-down"),
    (r"\b(percent|%|rate|margin)\b", "percent"),
    (r"\b(metric|metrics|stat|stats|kpi|dashboard|analytic|measure)\b", "bar-chart"),
    (r"\b(market|share|distribution|breakdown|allocation)\b", "pie-chart"),
    (r"\b(target|goal|objective|aim|focus|hit|achieve)\b", "target"),

    # Org
    (r"\b(business|enterprise|company|companies|b2b|account)\b", "briefcase"),
    (r"\b(office|building|hq|headquarter|location|branch)\b", "building"),

    # Product / tech (general)
    (r"\b(launch|launched|launching|ship|shipped|release|released|deploy)\b", "rocket"),
    (r"\b(fast|speed|performance|optimize|optimized|quick|instant|realtime)\b", "zap"),
    (r"\b(code|developer|engineer|engineering)\b", "code"),
    (r"\b(global|international|worldwide|country|countries|region|european|european.?data)\b", "globe"),
    (r"\b(web|website|browser|desktop|laptop|portal)\b", "laptop"),
    (r"\b(cloud|saas|aws|azure|gcp|hosting|infrastructure)\b", "cloud"),

    # Communication
    (r"\b(email|mail|inbox|newsletter|campaign|message)\b", "mail"),
    (r"\b(chat|messaging|conversation|talk|discuss|comment)\b", "message-circle"),
    (r"\b(call|calls|phone|voice|dial|hotline)\b", "phone"),
    (r"\b(send|sent|outreach|delivery|deliver|notify|notification)\b", "send"),

    # Quality / status
    (r"\b(soc.?2|hipaa|gdpr|compliance|compliant|audit)\b", "shield-check"),
    (r"\b(secure|security|safe|safety|protect|protection|sso|saml|scim)\b", "shield"),
    (r"\b(verified|certified|approved|trusted|guaranteed|reliable)\b", "shield-check"),
    (r"\b(risk|warning|alert|caution|issue|problem|concern)\b", "alert-circle"),
    (r"\b(info|information|note|details|context|background)\b", "info"),
    (r"\b(quality|premium|top|best|excellent|outstanding|five.?star|5.?star)\b", "star"),
    (r"\b(award|winner|winning|recognition|recognized|honored)\b", "award"),

    # Time
    (r"\b(schedule|calendar|date|deadline|quarterly|annual|monthly|weekly|offsite|planning)\b", "calendar"),
    (r"\b(time|hour|minute|day|wait)\b", "clock"),

    # Operations
    (r"\b(setting|settings|config|configuration|setup|preference)\b", "settings"),
    (r"\b(tool|tools|toolkit|utility|equipment|maintenance)\b", "tool"),
    (r"\b(product|products|package|sku|inventory|catalog)\b", "package"),
    (r"\b(layer|layers|stack|architecture|platform|foundation)\b", "layers"),

    # Strategy / ideas
    (r"\b(idea|ideas|innovation|creative|brainstorm|insight|inspiration)\b", "lightbulb"),
    (r"\b(strategy|strategic|direction|vision|navigate|north.?star)\b", "compass"),
    (r"\b(milestone|milestones|achievement|flag|checkpoint|landmark)\b", "flag"),
    (r"\b(map|geography|territory|where|place)\b", "map-pin"),
    (r"\b(unlock|access|key|credentials|permission|auth|authentication)\b", "key"),

    # Quality
    (r"\b(search|find|discover|explore|research|investigate)\b", "search"),
    (r"\b(filter|sort|organize|categorize|segment)\b", "filter"),
    (r"\b(learn|learning|education|training|course|tutorial|guide)\b", "book-open"),
    (r"\b(save|saved|favorite|bookmark|important|priority)\b", "bookmark"),

    # Confirmations / actions
    (r"\b(done|complete|completed|finished|delivered|achieved|success|shipped)\b", "check"),
    (r"\b(stop|cancel|reject|deny|fail|failed|blocked)\b", "x"),
    (r"\b(next|forward|continue|proceed|advance|onward)\b", "arrow-right"),
]


def pick_icon(text: str) -> str:
    """Return the icon name best matching this text content."""
    lowered = text.lower()
    for pattern, icon in _RULES:
        if re.search(pattern, lowered):
            return icon
    return "circle"
