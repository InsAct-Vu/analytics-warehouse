"""
Mock Data Generation Script for Analytics Warehouse

This script generates realistic sample CSV data for testing the ELT pipeline.
The data follows actual business patterns and maintains referential integrity.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os

# Set seed for reproducibility
np.random.seed(42)
random.seed(42)

# Configuration
DATA_DIR = "data"
NUM_LEADS = 100
NUM_DEALS = 75
NUM_UNITS = 50
DAYS_OF_OCCUPANCY = 365
NUM_INVOICES = 200
NUM_MARKETING_DAYS = 90


def ensure_directories():
    """Create data directories if they don't exist"""
    dirs = [
        f"{DATA_DIR}/crm",
        f"{DATA_DIR}/property",
        f"{DATA_DIR}/marketing",
        f"{DATA_DIR}/finance"
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)


def generate_crm_leads(n=NUM_LEADS):
    """Generate realistic CRM leads data"""
    print(f"Generating {n} CRM leads...")

    first_names = ["John", "Jane", "Michael", "Sarah", "David", "Emily", "Robert", "Lisa",
                   "James", "Mary", "William", "Patricia", "Richard", "Jennifer", "Thomas", "Linda"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
                  "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson"]

    leads = []
    for i in range(n):
        first = random.choice(first_names)
        last = random.choice(last_names)
        created = datetime.now() - timedelta(days=random.randint(1, 730))
        updated = created + timedelta(days=random.randint(0, 60))

        leads.append({
            'lead_id': f'LEAD-{i+1:05d}',
            'first_name': first,
            'last_name': last,
            'email': f'{first.lower()}.{last.lower()}@example.com',
            'phone': f'{random.randint(200,999)}-{random.randint(200,999)}-{random.randint(1000,9999)}',
            'source_channel': np.random.choice(
                ['organic', 'paid_search', 'referral', 'social'],
                p=[0.3, 0.35, 0.2, 0.15]
            ),
            'created_at': created.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': updated.strftime('%Y-%m-%d %H:%M:%S'),
            'lead_status': np.random.choice(
                ['new', 'contacted', 'qualified', 'unqualified'],
                p=[0.2, 0.3, 0.35, 0.15]
            ),
            'assigned_to_user_id': f'USER-{random.randint(1, 10):03d}'
        })

    return pd.DataFrame(leads)


def generate_crm_deals(leads_df, n=NUM_DEALS):
    """Generate deals linked to qualified leads"""
    print(f"Generating {n} CRM deals...")

    qualified_leads = leads_df[leads_df['lead_status'] == 'qualified']['lead_id'].tolist()

    if len(qualified_leads) < n:
        n = len(qualified_leads)

    selected_leads = random.sample(qualified_leads, n)

    stages = ['prospecting', 'qualification', 'proposal', 'negotiation', 'closed_won', 'closed_lost']

    deals = []
    for i, lead_id in enumerate(selected_leads):
        created = datetime.now() - timedelta(days=random.randint(1, 540))
        stage = np.random.choice(stages, p=[0.15, 0.2, 0.25, 0.2, 0.15, 0.05])

        # Deal value with realistic distribution
        base_value = np.random.lognormal(10, 1)
        deal_value = round(min(base_value, 500000), 2)

        expected_close = created + timedelta(days=random.randint(30, 180))
        actual_close = None
        if stage in ['closed_won', 'closed_lost']:
            actual_close = created + timedelta(days=random.randint(30, 150))

        probability = 0.95 if stage == 'closed_won' else (
            0.05 if stage == 'closed_lost' else round(random.uniform(0.1, 0.8), 2)
        )

        deals.append({
            'deal_id': f'DEAL-{i+1:05d}',
            'lead_id': lead_id,
            'deal_name': f'Enterprise Solution - {i+1}',
            'deal_value': deal_value,
            'probability': probability,
            'stage': stage,
            'expected_close_date': expected_close.strftime('%Y-%m-%d'),
            'actual_close_date': actual_close.strftime('%Y-%m-%d') if actual_close else None,
            'created_at': created.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': (created + timedelta(days=random.randint(0, 60))).strftime('%Y-%m-%d %H:%M:%S')
        })

    return pd.DataFrame(deals)


def generate_property_units(n=NUM_UNITS):
    """Generate property units"""
    print(f"Generating {n} property units...")

    streets = ["Oak", "Maple", "Pine", "Elm", "Cedar", "Birch", "Willow", "Spruce"]
    cities = ["Austin", "Seattle", "Denver", "Portland", "San Diego", "Phoenix"]
    states = {"Austin": "TX", "Seattle": "WA", "Denver": "CO", "Portland": "OR", "San Diego": "CA", "Phoenix": "AZ"}

    units = []
    for i in range(n):
        city = random.choice(cities)
        street = random.choice(streets)
        unit_type = np.random.choice(['studio', '1bed', '2bed', '3bed'], p=[0.2, 0.35, 0.3, 0.15])

        # Square feet based on unit type
        sq_ft_map = {'studio': (400, 600), '1bed': (600, 900), '2bed': (900, 1400), '3bed': (1200, 2000)}
        sq_ft = random.randint(*sq_ft_map[unit_type])

        units.append({
            'unit_id': f'UNIT-{i+1:04d}',
            'property_name': f'{street} Street Apartments',
            'unit_number': f'{random.randint(100, 999)}',
            'unit_type': unit_type,
            'square_feet': sq_ft,
            'city': city,
            'state': states[city],
            'zip_code': f'{random.randint(10000, 99999)}',
            'acquisition_date': (datetime.now() - timedelta(days=random.randint(365, 1825))).strftime('%Y-%m-%d'),
            'is_active': True
        })

    return pd.DataFrame(units)


def generate_occupancy(units_df, days=DAYS_OF_OCCUPANCY):
    """Generate daily occupancy records"""
    print(f"Generating {days} days of occupancy data...")

    occupancy = []
    occ_id = 1

    for _, unit in units_df.iterrows():
        # Each unit has periods of occupancy
        current_date = datetime.now().date() - timedelta(days=days)
        end_date = datetime.now().date()

        while current_date <= end_date:
            # Simulate occupancy periods (85% average occupancy)
            is_occupied = random.random() < 0.85

            if is_occupied:
                # Create a lease period
                lease_start = current_date
                lease_duration = random.randint(180, 365)
                lease_end = lease_start + timedelta(days=lease_duration)
                tenant_id = f'TENANT-{random.randint(1, 1000):05d}'

                # Monthly rent based on unit characteristics
                base_rent = unit['square_feet'] * 1.5
                monthly_rent = round(base_rent + random.gauss(0, 100), 2)

                # Add occupancy records for this lease period
                lease_date = lease_start
                while lease_date <= min(lease_end, end_date):
                    occupancy.append({
                        'occupancy_id': f'OCC-{occ_id:08d}',
                        'unit_id': unit['unit_id'],
                        'date': lease_date.strftime('%Y-%m-%d'),
                        'is_occupied': True,
                        'tenant_id': tenant_id,
                        'lease_start_date': lease_start.strftime('%Y-%m-%d'),
                        'lease_end_date': lease_end.strftime('%Y-%m-%d'),
                        'monthly_rent': monthly_rent
                    })
                    occ_id += 1
                    lease_date += timedelta(days=1)

                current_date = lease_end + timedelta(days=1)
            else:
                # Vacant period
                vacant_days = random.randint(15, 60)
                current_date += timedelta(days=vacant_days)

    return pd.DataFrame(occupancy)


def generate_revenue(occupancy_df):
    """Generate revenue transactions from occupancy"""
    print("Generating revenue data...")

    revenue = []
    rev_id = 1

    # Group occupancy by unit and month to generate rent payments
    occupancy_df['date'] = pd.to_datetime(occupancy_df['date'])
    occupancy_df['month'] = occupancy_df['date'].dt.to_period('M')

    monthly_occupied = occupancy_df[occupancy_df['is_occupied']].groupby(
        ['unit_id', 'month', 'monthly_rent']
    ).first().reset_index()

    for _, row in monthly_occupied.iterrows():
        # Regular rent payment (usually first of month)
        payment_date = row['month'].to_timestamp() + timedelta(days=random.randint(1, 5))

        revenue.append({
            'revenue_id': f'REV-{rev_id:06d}',
            'unit_id': row['unit_id'],
            'transaction_date': payment_date.strftime('%Y-%m-%d'),
            'revenue_type': 'rent',
            'amount': row['monthly_rent'],
            'payment_method': np.random.choice(['ach', 'credit_card', 'check'], p=[0.6, 0.3, 0.1]),
            'invoice_id': f'INV-{rev_id:06d}'
        })
        rev_id += 1

        # Occasional late fees (10% of payments)
        if random.random() < 0.1:
            revenue.append({
                'revenue_id': f'REV-{rev_id:06d}',
                'unit_id': row['unit_id'],
                'transaction_date': (payment_date + timedelta(days=random.randint(5, 15))).strftime('%Y-%m-%d'),
                'revenue_type': 'late_fee',
                'amount': round(row['monthly_rent'] * 0.05, 2),
                'payment_method': np.random.choice(['ach', 'credit_card', 'check'], p=[0.6, 0.3, 0.1]),
                'invoice_id': f'INV-{rev_id:06d}'
            })
            rev_id += 1

    return pd.DataFrame(revenue)


def generate_marketing_campaigns():
    """Generate marketing campaign master data"""
    print("Generating marketing campaigns...")

    campaigns = []
    campaign_names = [
        "Q4 Brand Awareness", "Spring Housing Promo", "Lease Renewal Campaign",
        "New Development Launch", "Summer Move-In Special", "Student Housing Drive",
        "Luxury Segment Focus", "Pet-Friendly Properties"
    ]

    for i, name in enumerate(campaign_names):
        platform = random.choice(['google_ads', 'facebook_ads'])
        start_date = datetime.now() - timedelta(days=random.randint(30, 180))
        duration = random.randint(30, 120)

        campaigns.append({
            'campaign_id': f'CAMP-{i+1:04d}',
            'campaign_name': name,
            'platform': platform,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': (start_date + timedelta(days=duration)).strftime('%Y-%m-%d'),
            'budget': round(random.uniform(5000, 50000), 2),
            'objective': random.choice(['awareness', 'consideration', 'conversion']),
            'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })

    return pd.DataFrame(campaigns)


def generate_google_ads(campaigns_df, days=NUM_MARKETING_DAYS):
    """Generate Google Ads performance data"""
    print(f"Generating {days} days of Google Ads data...")

    google_campaigns = campaigns_df[campaigns_df['platform'] == 'google_ads']

    ads = []
    ad_id = 1

    for _, campaign in google_campaigns.iterrows():
        start = pd.to_datetime(campaign['start_date'])
        end = pd.to_datetime(campaign['end_date'])
        current = start

        while current <= min(end, datetime.now()):
            impressions = random.randint(1000, 10000)
            clicks = int(impressions * random.uniform(0.01, 0.05))  # CTR 1-5%
            conversions = int(clicks * random.uniform(0.02, 0.08))  # CVR 2-8%

            ads.append({
                'ad_id': f'GOOGLE-AD-{ad_id:06d}',
                'campaign_id': campaign['campaign_id'],
                'date': current.strftime('%Y-%m-%d'),
                'impressions': impressions,
                'clicks': clicks,
                'spend': round(clicks * random.uniform(2, 8), 2),
                'conversions': conversions,
                'campaign_name': campaign['campaign_name']
            })
            ad_id += 1
            current += timedelta(days=1)

    return pd.DataFrame(ads)


def generate_facebook_ads(campaigns_df, days=NUM_MARKETING_DAYS):
    """Generate Facebook Ads performance data"""
    print(f"Generating {days} days of Facebook Ads data...")

    fb_campaigns = campaigns_df[campaigns_df['platform'] == 'facebook_ads']

    ads = []
    ad_id = 1

    for _, campaign in fb_campaigns.iterrows():
        start = pd.to_datetime(campaign['start_date'])
        end = pd.to_datetime(campaign['end_date'])
        current = start

        while current <= min(end, datetime.now()):
            impressions = random.randint(5000, 50000)  # Facebook has higher reach
            clicks = int(impressions * random.uniform(0.005, 0.03))  # CTR 0.5-3%
            conversions = int(clicks * random.uniform(0.01, 0.05))  # CVR 1-5%

            ads.append({
                'ad_id': f'FB-AD-{ad_id:06d}',
                'campaign_id': campaign['campaign_id'],
                'date': current.strftime('%Y-%m-%d'),
                'impressions': impressions,
                'clicks': clicks,
                'spend': round(clicks * random.uniform(1, 5), 2),
                'conversions': conversions,
                'campaign_name': campaign['campaign_name']
            })
            ad_id += 1
            current += timedelta(days=1)

    return pd.DataFrame(ads)


def generate_invoices(leads_df, n=NUM_INVOICES):
    """Generate invoice data"""
    print(f"Generating {n} invoices...")

    invoices = []
    for i in range(n):
        invoice_date = datetime.now() - timedelta(days=random.randint(1, 365))
        due_date = invoice_date + timedelta(days=30)

        # Use leads as customers
        customer_id = random.choice(leads_df['lead_id'].tolist())

        invoices.append({
            'invoice_id': f'INV-{i+1:06d}',
            'customer_id': customer_id,
            'invoice_date': invoice_date.strftime('%Y-%m-%d'),
            'due_date': due_date.strftime('%Y-%m-%d'),
            'total_amount': round(random.uniform(500, 50000), 2),
            'status': np.random.choice(
                ['draft', 'sent', 'paid', 'overdue', 'cancelled'],
                p=[0.05, 0.15, 0.60, 0.15, 0.05]
            ),
            'created_at': invoice_date.strftime('%Y-%m-%d %H:%M:%S')
        })

    return pd.DataFrame(invoices)


def generate_payments(invoices_df):
    """Generate payment data for paid invoices"""
    print("Generating payments...")

    paid_invoices = invoices_df[invoices_df['status'] == 'paid']

    payments = []
    for i, invoice in paid_invoices.iterrows():
        payment_date = pd.to_datetime(invoice['invoice_date']) + timedelta(days=random.randint(1, 45))

        payments.append({
            'payment_id': f'PAY-{i+1:06d}',
            'invoice_id': invoice['invoice_id'],
            'payment_date': payment_date.strftime('%Y-%m-%d'),
            'amount': invoice['total_amount'],
            'payment_method': np.random.choice(
                ['credit_card', 'ach', 'check', 'wire'],
                p=[0.4, 0.35, 0.15, 0.1]
            ),
            'transaction_id': f'TXN-{random.randint(100000, 999999)}',
            'created_at': payment_date.strftime('%Y-%m-%d %H:%M:%S')
        })

    return pd.DataFrame(payments)


def main():
    """Main execution function"""
    print("=" * 60)
    print("Analytics Warehouse - Mock Data Generation")
    print("=" * 60)
    print()

    ensure_directories()

    # CRM Data
    print("\n--- CRM Data ---")
    leads = generate_crm_leads()
    deals = generate_crm_deals(leads)
    leads.to_csv(f'{DATA_DIR}/crm/leads.csv', index=False)
    deals.to_csv(f'{DATA_DIR}/crm/deals.csv', index=False)

    # Property Data
    print("\n--- Property Data ---")
    units = generate_property_units()
    occupancy = generate_occupancy(units)
    revenue = generate_revenue(occupancy)
    units.to_csv(f'{DATA_DIR}/property/units.csv', index=False)
    occupancy.to_csv(f'{DATA_DIR}/property/occupancy.csv', index=False)
    revenue.to_csv(f'{DATA_DIR}/property/revenue.csv', index=False)

    # Marketing Data
    print("\n--- Marketing Data ---")
    campaigns = generate_marketing_campaigns()
    google_ads = generate_google_ads(campaigns)
    facebook_ads = generate_facebook_ads(campaigns)
    campaigns.to_csv(f'{DATA_DIR}/marketing/campaigns.csv', index=False)
    google_ads.to_csv(f'{DATA_DIR}/marketing/google_ads.csv', index=False)
    facebook_ads.to_csv(f'{DATA_DIR}/marketing/facebook_ads.csv', index=False)

    # Finance Data
    print("\n--- Finance Data ---")
    invoices = generate_invoices(leads)
    payments = generate_payments(invoices)
    invoices.to_csv(f'{DATA_DIR}/finance/invoices.csv', index=False)
    payments.to_csv(f'{DATA_DIR}/finance/payments.csv', index=False)

    print("\n" + "=" * 60)
    print("Data Generation Complete!")
    print("=" * 60)
    print(f"\nGenerated files:")
    print(f"  CRM:       {len(leads)} leads, {len(deals)} deals")
    print(f"  Property:  {len(units)} units, {len(occupancy)} occupancy records, {len(revenue)} revenue transactions")
    print(f"  Marketing: {len(campaigns)} campaigns, {len(google_ads)} Google ads, {len(facebook_ads)} Facebook ads")
    print(f"  Finance:   {len(invoices)} invoices, {len(payments)} payments")
    print()


if __name__ == '__main__':
    main()
