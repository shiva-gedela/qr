"""
apps/ai_assistant/services.py

AI Marketplace Assistant with deterministic local fallbacks when GEMINI_API_KEY is unset.
IMPORTANT: Engagement risk indicators NEVER claim to definitively detect fake followers —
they always return confidence_level, data_basis, and explicit limitations.
"""

from decimal import Decimal
from apps.creators.models import CreatorProfile


def recommend_creators(city='Hyderabad', category_slug='', max_budget=None, limit=6):
    qs = CreatorProfile.objects.filter(is_active=True).prefetch_related('categories', 'social_accounts', 'rate_cards')
    scored = []
    for c in qs:
        score = 50
        reasons = []
        if city and city.lower() in (c.city or '').lower():
            score += 20
            reasons.append(f'Based in {c.city}')
        if category_slug and c.categories.filter(slug=category_slug).exists():
            score += 20
            reasons.append('Matches target category')
        if c.is_verified:
            score += 10
            reasons.append('Admin-verified profile')
        start_price = c.starting_price
        if max_budget is not None and start_price is not None:
            if start_price <= Decimal(str(max_budget)):
                score += 10
                reasons.append(f'Within ₹{max_budget} budget')
            else:
                score -= 20
        scored.append({
            'creator_id': c.pk,
            'display_name': c.display_name,
            'slug': c.slug,
            'city': c.city,
            'starting_price': str(start_price) if start_price is not None else None,
            'match_score': max(0, min(100, score)),
            'reasons': reasons or ['Active QRouteX creator'],
            'metrics_verified': c.has_verified_social_metrics,
        })
    scored.sort(key=lambda x: x['match_score'], reverse=True)
    return scored[:limit]


def generate_campaign_brief(business_name, category='Food', city='Hyderabad', platform='instagram', goal='Foot traffic'):
    return {
        'provider': 'deterministic_local_template',
        'note': 'Configure GEMINI_API_KEY in .env for LLM-generated custom variations.',
        'title': f'{business_name} × {city} {category} Creator Spotlight',
        'description': f'Partner with local {city} creators on {platform.title()} to drive {goal.lower()} for {business_name}.',
        'deliverables': [
            f'1× {platform.title()} hero post/reel featuring authentic experience',
            '2× Story frames with location tag & call-to-action',
            'Include clear sponsored disclosure (#ad / Paid Partnership per ASCI guidelines)',
        ],
        'content_ideas': [
            f'Day-in-the-life visit to {business_name} in {city}',
            'Quick top-3 highlights reel in Telugu/English',
            'Behind-the-scenes founder story + special offer code',
        ],
    }


def suggest_budget(platform='instagram', followers=25000):
    f = max(1000, int(followers or 25000))
    base_rate = 0.08 if platform == 'youtube' else 0.06
    suggested = round((f * base_rate) / 100) * 100
    suggested = max(1000, min(50000, suggested))
    return {
        'platform': platform,
        'followers_assumed': f,
        'recommended_min_inr': int(suggested * 0.75),
        'recommended_target_inr': int(suggested),
        'recommended_max_inr': int(suggested * 1.35),
        'note': 'Estimate only based on illustrative Indian micro/mid-creator ranges. Actual pricing is agreed directly between parties.',
    }


def evaluate_engagement_risk(creator: CreatorProfile):
    accounts = list(creator.social_accounts.all())
    if not accounts:
        return {
            'risk_level': 'insufficient_data',
            'confidence_level': 'low',
            'data_basis': 'none',
            'indicators': ['No social accounts linked yet.'],
            'limitations': 'AI cannot assess engagement without authorized metrics. This is NOT a fake-follower verdict.',
        }

    any_api_verified = any(a.is_api_verified for a in accounts)
    indicators = []
    risk_score = 0
    for acc in accounts:
        if acc.followers_count and acc.engagement_rate is not None:
            er = float(acc.engagement_rate)
            if acc.followers_count >= 50000 and er < 0.5:
                risk_score += 2
                indicators.append(f'{acc.get_platform_display()} ({acc.handle}): unusually low engagement ({er}%) for {acc.followers_count} followers.')
            elif er > 25.0:
                risk_score += 1
                indicators.append(f'{acc.get_platform_display()} ({acc.handle}): unusually high engagement ({er}%) — verify source metrics.')
        else:
            indicators.append(f'{acc.get_platform_display()} ({acc.handle}): incomplete metrics provided.')

    if not indicators:
        indicators.append('No anomalous ratios observed in the available metrics.')

    return {
        'risk_level': 'elevated' if risk_score >= 2 else ('watch' if risk_score == 1 else 'normal'),
        'confidence_level': 'medium' if any_api_verified else 'low',
        'data_basis': 'official_api_verified' if any_api_verified else 'manual_entry_self_reported',
        'indicators': indicators,
        'limitations': (
            'Indicators reflect statistical heuristics on available data only and CANNOT definitively identify fake followers. '
            'Self-reported metrics carry low confidence until verified via official platform APIs.'
        ),
    }
