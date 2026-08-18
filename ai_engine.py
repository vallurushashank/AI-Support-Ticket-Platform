import re
from collections import Counter

from database import (
    get_tickets,
    get_knowledge_articles,
)


# ============================================================
# SUPPORTIQ AI ENGINE
# ============================================================

"""
SupportIQ AI Ticket Intelligence Engine.

Responsibilities:
    1. Analyze ticket text
    2. Recommend category
    3. Recommend priority
    4. Recommend support team
    5. Find similar historical tickets
    6. Find relevant knowledge-base articles
    7. Generate suggested resolution

This version uses local rule-based intelligence so that
SupportIQ remains completely functional without requiring
an external AI API.
"""


# ============================================================
# CATEGORY KEYWORDS
# ============================================================

CATEGORY_KEYWORDS = {

    "Hardware": [
        "laptop",
        "computer",
        "desktop",
        "keyboard",
        "mouse",
        "monitor",
        "printer",
        "hardware",
        "screen",
        "display",
        "battery",
        "charger",
    ],

    "Software": [
        "software",
        "application",
        "app",
        "program",
        "install",
        "installation",
        "crash",
        "error",
        "bug",
        "update",
    ],

    "Network": [
        "network",
        "internet",
        "wifi",
        "wi-fi",
        "vpn",
        "connection",
        "connectivity",
        "router",
        "ethernet",
        "dns",
    ],

    "Security": [
        "security",
        "password",
        "phishing",
        "malware",
        "virus",
        "hacked",
        "breach",
        "unauthorized",
        "authentication",
        "login",
        "account",
    ],

    "Access Management": [
        "access",
        "permission",
        "permissions",
        "role",
        "privilege",
        "locked",
        "unlock",
        "account access",
    ],

    "Email": [
        "email",
        "mail",
        "outlook",
        "gmail",
        "inbox",
        "attachment",
        "send email",
        "receive email",
    ],

    "Database": [
        "database",
        "sql",
        "query",
        "table",
        "oracle",
        "mysql",
        "postgres",
        "data",
    ],

}


# ============================================================
# TEAM MAPPING
# ============================================================

CATEGORY_TEAM_MAPPING = {

    "Hardware": "Hardware Support",

    "Software": "Application Support",

    "Network": "Network Operations",

    "Security": "Security Operations",

    "Access Management": "Identity & Access Management",

    "Email": "Messaging Support",

    "Database": "Database Administration",

}


# ============================================================
# PRIORITY KEYWORDS
# ============================================================

HIGH_PRIORITY_KEYWORDS = [

    "critical",
    "urgent",
    "emergency",
    "down",
    "outage",
    "production down",
    "security breach",
    "hacked",
    "ransomware",
    "data loss",
    "major outage",
    "cannot access",
    "business stopped",
    "all users",
    "entire company",

]


MEDIUM_PRIORITY_KEYWORDS = [

    "important",
    "impacting",
    "unable",
    "not working",
    "failure",
    "problem",
    "issue",
    "error",

]


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(text):
    """
    Normalize text for analysis.
    """

    if not text:
        return ""

    text = str(text).lower()

    text = re.sub(
        r"[^a-z0-9\s\-]",
        " ",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


# ============================================================
# TOKENIZATION
# ============================================================

def tokenize(text):
    """
    Convert text into normalized word tokens.
    """

    normalized = normalize_text(text)

    if not normalized:
        return []

    return normalized.split()


# ============================================================
# CATEGORY PREDICTION
# ============================================================

def predict_category(
    subject,
    description,
):
    """
    Predict the most likely ticket category.
    """

    text = normalize_text(
        f"{subject} {description}"
    )

    if not text:

        return {
            "category": "Other",
            "confidence": 0,
            "matched_keywords": [],
        }

    category_scores = {}

    matched_keywords = {}

    for category, keywords in CATEGORY_KEYWORDS.items():

        score = 0
        matches = []

        for keyword in keywords:

            keyword_normalized = normalize_text(
                keyword
            )

            if keyword_normalized in text:

                score += 1

                matches.append(
                    keyword
                )

        category_scores[category] = score
        matched_keywords[category] = matches

    if not category_scores:

        return {
            "category": "Other",
            "confidence": 0,
            "matched_keywords": [],
        }

    best_category = max(
        category_scores,
        key=category_scores.get,
    )

    best_score = category_scores[
        best_category
    ]

    if best_score == 0:

        return {
            "category": "Other",
            "confidence": 0,
            "matched_keywords": [],
        }

    total_score = sum(
        category_scores.values()
    )

    confidence = round(
        (
            best_score
            / total_score
        ) * 100,
        2,
    ) if total_score else 0

    return {
        "category": best_category,
        "confidence": confidence,
        "matched_keywords": matched_keywords[
            best_category
        ],
        "scores": category_scores,
    }


# ============================================================
# PRIORITY PREDICTION
# ============================================================

def predict_priority(
    subject,
    description,
):
    """
    Recommend ticket priority based on impact
    and urgency indicators.
    """

    text = normalize_text(
        f"{subject} {description}"
    )

    high_matches = []

    medium_matches = []

    for keyword in HIGH_PRIORITY_KEYWORDS:

        if normalize_text(keyword) in text:

            high_matches.append(
                keyword
            )

    for keyword in MEDIUM_PRIORITY_KEYWORDS:

        if normalize_text(keyword) in text:

            medium_matches.append(
                keyword
            )

    if high_matches:

        priority = "High"

        confidence = min(
            95,
            60 + len(high_matches) * 10,
        )

    elif medium_matches:

        priority = "Medium"

        confidence = min(
            85,
            55 + len(medium_matches) * 5,
        )

    else:

        priority = "Low"

        confidence = 65

    return {
        "priority": priority,
        "confidence": confidence,
        "matched_keywords": (
            high_matches
            if high_matches
            else medium_matches
        ),
    }


# ============================================================
# TEAM RECOMMENDATION
# ============================================================

def recommend_team(category):
    """
    Recommend a support team based on category.
    """

    team = CATEGORY_TEAM_MAPPING.get(
        category,
        "Service Desk",
    )

    return {
        "team": team,
        "reason": (
            f"Category '{category}' is normally "
            f"handled by the {team} team."
        ),
    }


# ============================================================
# SIMILARITY SCORE
# ============================================================

def calculate_similarity(
    text_a,
    text_b,
):
    """
    Calculate simple keyword-overlap similarity.
    """

    tokens_a = set(
        tokenize(text_a)
    )

    tokens_b = set(
        tokenize(text_b)
    )

    if not tokens_a or not tokens_b:

        return 0

    common_tokens = (
        tokens_a.intersection(
            tokens_b
        )
    )

    union_tokens = (
        tokens_a.union(
            tokens_b
        )
    )

    if not union_tokens:

        return 0

    return round(
        (
            len(common_tokens)
            / len(union_tokens)
        ) * 100,
        2,
    )


# ============================================================
# FIND SIMILAR TICKETS
# ============================================================

def find_similar_tickets(
    subject,
    description,
    limit=5,
):
    """
    Find historically similar tickets.
    """

    try:

        tickets = get_tickets()

    except Exception:

        return []

    current_text = (
        f"{subject} {description}"
    )

    results = []

    for ticket in tickets:

        (
            database_id,
            ticket_id,
            name,
            email,
            old_subject,
            old_description,
            category,
            priority,
            status,
            resolution_notes,
        ) = ticket

        historical_text = (
            f"{old_subject} "
            f"{old_description}"
        )

        similarity = calculate_similarity(
            current_text,
            historical_text,
        )

        if similarity <= 0:

            continue

        results.append(
            {
                "database_id": database_id,
                "ticket_id": ticket_id,
                "subject": old_subject,
                "category": category,
                "priority": priority,
                "status": status,
                "resolution_notes": (
                    resolution_notes or ""
                ),
                "similarity": similarity,
            }
        )

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True,
    )

    return results[:limit]


# ============================================================
# KNOWLEDGE BASE SEARCH
# ============================================================

def find_knowledge_articles(
    subject,
    description,
    limit=5,
):
    """
    Find knowledge-base articles relevant
    to the current ticket.
    """

    try:

        articles = get_knowledge_articles()

    except Exception:

        return []

    current_text = (
        f"{subject} {description}"
    )

    results = []

    for article in articles:

        (
            article_id,
            title,
            keywords,
            solution,
        ) = article

        article_text = (
            f"{title} "
            f"{keywords} "
            f"{solution}"
        )

        similarity = calculate_similarity(
            current_text,
            article_text,
        )

        if similarity <= 0:

            continue

        results.append(
            {
                "article_id": article_id,
                "title": title,
                "keywords": keywords,
                "solution": solution,
                "relevance": similarity,
            }
        )

    results.sort(
        key=lambda item: item["relevance"],
        reverse=True,
    )

    return results[:limit]


# ============================================================
# SUGGESTED RESOLUTION
# ============================================================

def generate_resolution_suggestion(
    subject,
    description,
    category,
):
    """
    Generate a first-level resolution suggestion.

    Knowledge-base articles are preferred when available.
    """

    articles = find_knowledge_articles(
        subject,
        description,
        limit=3,
    )

    if articles:

        best_article = articles[0]

        return {
            "source": "Knowledge Base",
            "suggestion": best_article[
                "solution"
            ],
            "article": best_article[
                "title"
            ],
            "confidence": best_article[
                "relevance"
            ],
        }

    # --------------------------------------------------------
    # CATEGORY FALLBACKS
    # --------------------------------------------------------

    suggestions = {

        "Hardware": (
            "Verify the hardware connection, "
            "power status, device drivers, and "
            "whether the issue occurs on another device."
        ),

        "Software": (
            "Verify the application version, "
            "restart the application, check for updates, "
            "and reproduce the issue if possible."
        ),

        "Network": (
            "Check network connectivity, VPN status, "
            "DNS configuration, and whether other "
            "users are experiencing the same issue."
        ),

        "Security": (
            "Verify the affected account or device, "
            "check for suspicious activity, and "
            "escalate potential security incidents "
            "to the Security Operations team."
        ),

        "Access Management": (
            "Verify the user's identity, required role "
            "or permissions, account status, and "
            "access-control configuration."
        ),

        "Email": (
            "Verify mailbox connectivity, credentials, "
            "mailbox capacity, email configuration, "
            "and whether the issue affects sending "
            "or receiving messages."
        ),

        "Database": (
            "Check database connectivity, query errors, "
            "service availability, and relevant database "
            "logs before escalating."
        ),

    }

    suggestion = suggestions.get(
        category,
        (
            "Review the ticket details, reproduce "
            "the issue, check relevant system logs, "
            "and identify whether escalation is required."
        ),
    )

    return {
        "source": "AI Recommendation",
        "suggestion": suggestion,
        "article": None,
        "confidence": 60,
    }


# ============================================================
# COMPLETE TICKET ANALYSIS
# ============================================================

def analyze_ticket(
    subject,
    description,
):
    """
    Perform complete SupportIQ ticket analysis.

    Returns:
        category
        priority
        team
        similar tickets
        knowledge articles
        suggested resolution
    """

    category_result = predict_category(
        subject,
        description,
    )

    category = category_result[
        "category"
    ]

    priority_result = predict_priority(
        subject,
        description,
    )

    priority = priority_result[
        "priority"
    ]

    team_result = recommend_team(
        category
    )

    similar_tickets = find_similar_tickets(
        subject,
        description,
    )

    knowledge_articles = (
        find_knowledge_articles(
            subject,
            description,
        )
    )

    resolution = (
        generate_resolution_suggestion(
            subject,
            description,
            category,
        )
    )

    return {

        "category": category_result,

        "priority": priority_result,

        "team": team_result,

        "similar_tickets": similar_tickets,

        "knowledge_articles": (
            knowledge_articles
        ),

        "resolution": resolution,

    }


# ============================================================
# DISPLAY-FRIENDLY AI SUMMARY
# ============================================================

def get_ai_summary(
    subject,
    description,
):
    """
    Return a compact AI analysis summary.
    """

    analysis = analyze_ticket(
        subject,
        description,
    )

    return {

        "category": analysis[
            "category"
        ]["category"],

        "category_confidence": analysis[
            "category"
        ]["confidence"],

        "priority": analysis[
            "priority"
        ]["priority"],

        "priority_confidence": analysis[
            "priority"
        ]["confidence"],

        "recommended_team": analysis[
            "team"
        ]["team"],

        "similar_ticket_count": len(
            analysis[
                "similar_tickets"
            ]
        ),

        "knowledge_article_count": len(
            analysis[
                "knowledge_articles"
            ]
        ),

        "resolution": analysis[
            "resolution"
        ]["suggestion"],

    }