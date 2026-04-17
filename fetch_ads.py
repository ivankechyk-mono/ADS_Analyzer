from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
import pandas as pd
from config import GOOGLE_ADS_CONFIG, CUSTOMER_ID, DATE_RANGE, MIN_IMPRESSIONS

QUERY = f"""
    SELECT
        campaign.name,
        ad_group.name,
        ad_group_ad.ad.id,
        ad_group_ad.ad.responsive_search_ad.headlines,
        ad_group_ad.ad.responsive_search_ad.descriptions,
        ad_group_ad.ad_strength,
        metrics.impressions,
        metrics.clicks,
        metrics.ctr,
        metrics.conversions,
        metrics.cost_micros,
        metrics.cost_per_conversion
    FROM ad_group_ad
    WHERE
        ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
        AND ad_group_ad.status = 'ENABLED'
        AND campaign.status = 'ENABLED'
        AND metrics.impressions >= {MIN_IMPRESSIONS}
        AND segments.date DURING {DATE_RANGE}
"""


def _extract_texts(assets: list) -> list[str]:
    """Витягує текст з AdTextAsset list."""
    return [a.text for a in assets if a.text]


def fetch_ads() -> pd.DataFrame:
    client = GoogleAdsClient.load_from_dict(GOOGLE_ADS_CONFIG)
    service = client.get_service("GoogleAdsService")

    rows = []
    try:
        response = service.search(customer_id=CUSTOMER_ID, query=QUERY)
        for row in response:
            ad = row.ad_group_ad.ad
            rsa = ad.responsive_search_ad
            headlines = _extract_texts(rsa.headlines)
            descriptions = _extract_texts(rsa.descriptions)
            m = row.metrics

            rows.append({
                "ad_id":  ad.id,
                "campaign":  row.campaign.name,
                "ad_group":  row.ad_group.name,
                "headlines":    " | ".join(headlines),
                "descriptions": " | ".join(descriptions),
                "ad_strength":  row.ad_group_ad.ad_strength.name,
                "impressions":  m.impressions,
                "clicks":  m.clicks,
                "ctr":   round(m.ctr * 100, 2),
                "conversions":  round(m.conversions, 2),
                "cr":  round(m.conversions / m.clicks * 100, 2) if m.clicks else 0.0,
                "cost":  round(m.cost_micros / 1_000_000, 2),
                "cpa":  round(m.cost_per_conversion / 1_000_000, 2) if m.conversions else 0.0,
            })

    except GoogleAdsException as ex:
        for error in ex.failure.errors:
            print(f"[ERROR] {error.error_code}: {error.message}")
        raise

    df = pd.DataFrame(rows)
    df.to_csv("data/raw_ads.csv", index=False)
    print(f"Збережено {len(df)} оголошень → data/raw_ads.csv")
    return df


if __name__ == "__main__":
    fetch_ads()
