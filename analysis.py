# analysis.py
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

plt.switch_backend('Agg')  # safe for web servers (no display)

def load_sales_csv(path_or_buffer):
    """
    Load CSV or file-like object and normalize columns.
    Requires columns: order_date, order_id, product_id, product_name, quantity, unit_price
    Returns cleaned DataFrame with 'revenue' and 'year_month' columns.
    """
    df = pd.read_csv(path_or_buffer, parse_dates=['order_date'], infer_datetime_format=True)
    # strip column names
    df.columns = [c.strip() for c in df.columns]
    required = {'order_date', 'order_id', 'product_id', 'product_name', 'quantity', 'unit_price'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # sanitize numeric columns
    df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce').fillna(0).astype(int)
    df['unit_price'] = pd.to_numeric(df['unit_price'], errors='coerce').fillna(0.0)
    df['revenue'] = df['quantity'] * df['unit_price']
    df['year_month'] = df['order_date'].dt.to_period('M').astype(str)
    return df

def top_products(df, n=10, by='revenue'):
    """
    Return top n products by 'revenue' or 'quantity'.
    """
    if by not in ('revenue', 'quantity'):
        raise ValueError("by must be 'revenue' or 'quantity'")
    grouped = df.groupby(['product_id', 'product_name'], as_index=False).agg({
        'quantity': 'sum',
        'revenue': 'sum'
    })
    top = grouped.sort_values(by=by, ascending=False).head(n)
    return top

def monthly_trends(df):
    """
    Aggregate monthly metrics: revenue, quantity, orders.
    """
    monthly = df.groupby('year_month').agg(
        revenue=('revenue', 'sum'),
        quantity=('quantity', 'sum'),
        orders=('order_id', 'nunique')
    ).reset_index().sort_values('year_month')
    return monthly

def compute_kpis(df):
    """
    Compute simple KPIs and return dict.
    """
    total_revenue = float(df['revenue'].sum())
    total_orders = int(df['order_id'].nunique())
    total_items_sold = int(df['quantity'].sum())
    avg_order_value = total_revenue / total_orders if total_orders else 0.0
    avg_items_per_order = total_items_sold / total_orders if total_orders else 0.0

    monthly = df.groupby('year_month', as_index=False)['revenue'].sum()
    if not monthly.empty:
        best_row = monthly.loc[monthly['revenue'].idxmax()]
        best_month, best_month_revenue = best_row['year_month'], float(best_row['revenue'])
    else:
        best_month, best_month_revenue = None, 0.0

    return {
        'total_revenue': round(total_revenue, 2),
        'total_orders': total_orders,
        'total_items_sold': total_items_sold,
        'avg_order_value': round(avg_order_value, 2),
        'avg_items_per_order': round(avg_items_per_order, 2),
        'best_month': best_month,
        'best_month_revenue': round(best_month_revenue, 2)
    }

def create_top_products_chart(top_df, out_path, by='revenue'):
    """
    Save a bar chart to out_path (Path or str). top_df expected with columns: product_name, revenue
    """
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    labels = top_df['product_name'].astype(str).tolist()
    values = top_df[by].tolist()

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(range(len(labels)), values)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=40, ha='right')
    ax.set_ylabel(by.capitalize())
    ax.set_title(f"Top Products by {by.capitalize()}")
    plt.tight_layout()
    fig.savefig(str(out))
    plt.close(fig)

def create_monthly_trend_chart(monthly_df, out_path):
    """
    Save monthly revenue trend line chart to out_path.
    """
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(monthly_df['year_month'], monthly_df['revenue'], marker='o')
    ax.set_xticks(range(len(monthly_df)))
    ax.set_xticklabels(monthly_df['year_month'], rotation=40, ha='right')
    ax.set_ylabel('Revenue')
    ax.set_title('Monthly Revenue Trend')
    plt.tight_layout()
    fig.savefig(str(out))
    plt.close(fig)
